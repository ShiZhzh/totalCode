# five_class raylib port

This directory contains a standalone MinGW/Cygwin-friendly raylib version of the project.

## Structure

- `src/game_state.*`: board state, move placement, win detection
- `src/ai.*`: easy and hard computer move selection
- `src/replay.*`: save/load replay file
- `src/app.*`: raylib UI, scene flow, input handling
- `src/main.cpp`: program entry
- `third_party/raylib`: vendored raylib source
- `third_party/glfw`: standalone glfw source copy

## Build

Typical CMake flow:

```bash
cmake -S win -B win/build
cmake --build win/build
```

The default build now prefers the vendored `third_party/raylib` copy, so it does not need network access.

If you intentionally want to use a system raylib instead, configure it manually:

```bash
cmake -S win -B win/build \
  -DRAYLIB_INCLUDE_DIR=/path/to/raylib/include \
  -DRAYLIB_LIBRARY=/path/to/libraylib.a
```

The replay file is written as `five_class_replay.txt` in the current working directory when the game runs.
