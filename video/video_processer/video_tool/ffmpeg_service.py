import json
import os
import subprocess
import tempfile
from dataclasses import dataclass
from fractions import Fraction
from typing import Callable


LogFn = Callable[[str], None]


@dataclass
class VideoMeta:
    path: str
    duration: float
    width: int
    height: int
    video_codec: str
    pix_fmt: str
    fps: float
    has_audio: bool
    audio_codec: str
    sample_rate: int
    channels: int


def check_ffmpeg_available() -> bool:
    try:
        subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True, check=True)
        subprocess.run(["ffprobe", "-version"], capture_output=True, text=True, check=True)
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False


def _parse_fps(raw_fps: str) -> float:
    if not raw_fps or raw_fps == "0/0":
        return 0.0
    try:
        return float(Fraction(raw_fps))
    except Exception:
        return 0.0


def _probe_video(path: str) -> VideoMeta:
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration:stream=index,codec_type,codec_name,width,height,pix_fmt,avg_frame_rate,r_frame_rate,sample_rate,channels",
        "-of",
        "json",
        path,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", check=True)
    data = json.loads(result.stdout or "{}")

    streams = data.get("streams", [])
    format_info = data.get("format", {})
    duration = float(format_info.get("duration") or 0.0)

    video_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
    if video_stream is None:
        raise ValueError(f"文件不包含视频流: {path}")

    audio_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)

    raw_fps = str(video_stream.get("avg_frame_rate") or video_stream.get("r_frame_rate") or "0/0")
    fps = _parse_fps(raw_fps)

    return VideoMeta(
        path=path,
        duration=duration,
        width=int(video_stream.get("width") or 0),
        height=int(video_stream.get("height") or 0),
        video_codec=str(video_stream.get("codec_name") or "unknown"),
        pix_fmt=str(video_stream.get("pix_fmt") or "unknown"),
        fps=fps,
        has_audio=audio_stream is not None,
        audio_codec=str((audio_stream or {}).get("codec_name") or "none"),
        sample_rate=int((audio_stream or {}).get("sample_rate") or 0),
        channels=int((audio_stream or {}).get("channels") or 0),
    )


def _is_compatible_for_copy_concat(metas: list[VideoMeta]) -> bool:
    if not metas:
        return False
    base = metas[0]
    for meta in metas[1:]:
        if meta.video_codec != base.video_codec:
            return False
        if meta.width != base.width or meta.height != base.height:
            return False
        if meta.pix_fmt != base.pix_fmt:
            return False
        if abs(meta.fps - base.fps) > 0.01:
            return False
        if meta.has_audio != base.has_audio:
            return False
        if meta.has_audio:
            if meta.audio_codec != base.audio_codec:
                return False
            if meta.sample_rate != base.sample_rate:
                return False
            if meta.channels != base.channels:
                return False
    return True


def _log_meta(meta: VideoMeta, log: LogFn) -> None:
    log(
        "[合并] 文件信息 | "
        f"{meta.path} | "
        f"v:{meta.video_codec} {meta.width}x{meta.height} {meta.fps:.3f}fps {meta.pix_fmt} | "
        f"a:{meta.audio_codec} {meta.sample_rate}Hz {meta.channels}ch | "
        f"时长:{meta.duration:.3f}s"
    )


def _normalize_video_for_merge(
    meta: VideoMeta,
    output_path: str,
    target_width: int,
    target_height: int,
    target_fps: float,
    target_sample_rate: int,
    target_channels: int,
    log: LogFn,
) -> bool:
    safe_fps = max(target_fps, 24.0)
    safe_sample_rate = target_sample_rate if target_sample_rate > 0 else 48000
    safe_channels = target_channels if target_channels > 0 else 2

    vf = (
        f"scale={target_width}:{target_height}:force_original_aspect_ratio=decrease,"
        f"pad={target_width}:{target_height}:(ow-iw)/2:(oh-ih)/2:color=black,"
        f"fps={safe_fps:.3f}"
    )

    cmd = ["ffmpeg", "-y", "-i", meta.path]

    if meta.has_audio:
        cmd.extend(
            [
                "-vf",
                vf,
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                "20",
                "-pix_fmt",
                "yuv420p",
                "-r",
                f"{safe_fps:.3f}",
                "-af",
                "aresample=async=1:min_hard_comp=0.100:first_pts=0",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-ar",
                str(safe_sample_rate),
                "-ac",
                str(safe_channels),
                "-movflags",
                "+faststart",
                output_path,
            ]
        )
    else:
        duration = max(meta.duration, 0.1)
        cmd.extend(
            [
                "-f",
                "lavfi",
                "-t",
                f"{duration:.3f}",
                "-i",
                f"anullsrc=channel_layout={'stereo' if safe_channels >= 2 else 'mono'}:sample_rate={safe_sample_rate}",
                "-vf",
                vf,
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                "20",
                "-pix_fmt",
                "yuv420p",
                "-r",
                f"{safe_fps:.3f}",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-ar",
                str(safe_sample_rate),
                "-ac",
                str(safe_channels),
                "-shortest",
                "-movflags",
                "+faststart",
                output_path,
            ]
        )

    return run_ffmpeg_command(cmd, "合并-标准化", log)


def _concat_copy(files: list[str], output: str, log: LogFn) -> bool:
    list_file_path = ""
    try:
        with tempfile.NamedTemporaryFile("w", delete=False, suffix=".txt", encoding="utf-8", newline="\n") as tmp:
            list_file_path = tmp.name
            for file_path in files:
                safe_path = file_path.replace("'", "'\\''")
                tmp.write(f"file '{safe_path}'\n")

        cmd = [
            "ffmpeg",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-fflags",
            "+genpts",
            "-i",
            list_file_path,
            "-c",
            "copy",
            "-avoid_negative_ts",
            "make_zero",
            output,
        ]
        return run_ffmpeg_command(cmd, "合并", log)
    finally:
        if list_file_path and os.path.exists(list_file_path):
            os.remove(list_file_path)


def run_ffmpeg_command(cmd: list[str], task_name: str, log: LogFn) -> bool:
    log(f"[{task_name}] 执行命令：{' '.join(cmd)}")
    try:
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
        )

        assert process.stdout is not None
        for line in process.stdout:
            text = line.strip()
            if text:
                log(f"[{task_name}] {text}")

        process.wait()
        if process.returncode == 0:
            log(f"[{task_name}] 处理成功。")
            return True

        log(f"[{task_name}] 处理失败，退出码：{process.returncode}")
        return False
    except FileNotFoundError:
        log(f"[{task_name}] 未找到 ffmpeg，请检查环境变量 PATH。")
        return False
    except Exception as exc:
        log(f"[{task_name}] 发生异常：{exc}")
        return False


def merge_videos(files: list[str], output: str, log: LogFn) -> bool:
    normalized_dir = ""
    normalized_paths: list[str] = []
    try:
        metas = [_probe_video(path) for path in files]
        for meta in metas:
            _log_meta(meta, log)

        if _is_compatible_for_copy_concat(metas):
            log("[合并] 检测到参数一致，使用无损 copy 合并。")
            return _concat_copy(files, output, log)

        log("[合并] 检测到参数不一致，开始标准化转码以保证音画同步。")
        base = metas[0]
        target_width = base.width if base.width > 0 else 1920
        target_height = base.height if base.height > 0 else 1080
        target_fps = base.fps if base.fps > 0 else 30.0

        audio_sources = [m for m in metas if m.has_audio]
        target_sample_rate = audio_sources[0].sample_rate if audio_sources else 48000
        target_channels = audio_sources[0].channels if audio_sources else 2

        normalized_dir = tempfile.mkdtemp(prefix="merge_norm_")
        for index, meta in enumerate(metas):
            normalized_path = os.path.join(normalized_dir, f"norm_{index:03d}.mp4")
            ok = _normalize_video_for_merge(
                meta,
                normalized_path,
                target_width,
                target_height,
                target_fps,
                target_sample_rate,
                target_channels,
                log,
            )
            if not ok:
                return False
            normalized_paths.append(normalized_path)

        log("[合并] 标准化完成，开始合并标准化文件。")
        return _concat_copy(normalized_paths, output, log)
    except FileNotFoundError:
        log("[合并] 未找到 ffmpeg/ffprobe，请确认已安装并加入 PATH。")
        return False
    except subprocess.CalledProcessError as exc:
        message = exc.stderr.strip() if exc.stderr else str(exc)
        log(f"[合并] 元数据检测失败：{message}")
        return False
    except Exception as exc:
        log(f"[合并] 发生异常：{exc}")
        return False
    finally:
        for path in normalized_paths:
            if os.path.exists(path):
                os.remove(path)
        if normalized_dir and os.path.exists(normalized_dir):
            os.rmdir(normalized_dir)


def clip_video(
    input_file: str,
    start_time: str,
    end_time: str,
    output_file: str,
    reencode: bool,
    log: LogFn,
) -> bool:
    cmd = [
        "ffmpeg",
        "-y",
        "-ss",
        start_time,
        "-to",
        end_time,
        "-i",
        input_file,
    ]

    if reencode:
        cmd.extend(["-c:v", "libx264", "-c:a", "aac"])
    else:
        cmd.extend(["-c", "copy"])

    cmd.append(output_file)
    return run_ffmpeg_command(cmd, "剪辑", log)
