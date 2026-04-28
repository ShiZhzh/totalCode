"""
LLM gateway with strict schema validation.
"""
from __future__ import annotations

import json
import re
from typing import Any, Callable

from config import DEEPSEEK_API_KEY, DEEPSEEK_API_URL, DEEPSEEK_MODEL
from services.agent_prompt_builder import (
    build_analyst_messages,
    build_coach_messages,
    build_memory_update_messages,
    build_planner_messages,
    build_reviewer_messages,
    build_tool_answer_messages,
    build_tool_planner_messages,
)
from services.agent_schema import (
    SchemaValidationError,
    validate_analyst_output,
    validate_coach_output,
    validate_memory_update_output,
    validate_planner_output,
    validate_reviewer_output,
    validate_tool_answer_output,
    validate_tool_plan_output,
)


class LLMGatewayError(RuntimeError):
    pass


TransportCallable = Callable[[dict[str, Any]], dict[str, Any]]


class AgentLLMGateway:
    def __init__(
        self,
        api_key: str = DEEPSEEK_API_KEY,
        api_url: str = DEEPSEEK_API_URL,
        model: str = DEEPSEEK_MODEL,
        transport: TransportCallable | None = None,
    ):
        self.api_key = api_key
        self.api_url = api_url
        self.model = model
        self.transport = transport

    def _post_json(self, payload: dict[str, Any]) -> dict[str, Any]:
        if self.transport is not None:
            return self.transport(payload)

        import requests

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }
        response = requests.post(self.api_url, headers=headers, json=payload, timeout=90)
        if response.status_code != 200:
            raise LLMGatewayError(f"LLM call failed: {response.status_code} {response.text[:200]}")
        return response.json()

    def _call_strict_json(
        self,
        messages: list[dict[str, str]],
        validator: Callable[[dict[str, Any]], dict[str, Any]],
        temperature: float = 0.2,
        max_retries: int = 2,
    ) -> dict[str, Any]:
        last_error: Exception | None = None
        for _ in range(max_retries + 1):
            try:
                downgraded_response_format = False
                payload = {
                    "model": self.model,
                    "messages": messages,
                    "temperature": temperature,
                    "max_tokens": 4096,
                    "response_format": {"type": "json_object"},
                }
                try:
                    result = self._post_json(payload)
                except LLMGatewayError as exc:
                    if not self._is_response_format_unsupported(exc):
                        raise
                    payload.pop("response_format", None)
                    downgraded_response_format = True
                    result = self._post_json(payload)

                content = str(result["choices"][0]["message"]["content"])
                parsed = self._extract_json_object(content)
                validated = validator(parsed)
                request_snapshot = {
                    "model": payload.get("model"),
                    "temperature": payload.get("temperature"),
                    "max_tokens": payload.get("max_tokens"),
                    "messages": messages,
                    "response_format": payload.get("response_format", "disabled"),
                }
                return {
                    "data": validated,
                    "raw": result,
                    "request": request_snapshot,
                    "rawContent": content,
                    "meta": {"responseFormatDowngraded": downgraded_response_format},
                }
            except (KeyError, IndexError, TypeError, json.JSONDecodeError, SchemaValidationError, LLMGatewayError) as exc:
                last_error = exc
                continue
        raise LLMGatewayError(f"Strict JSON call failed after retries: {last_error}")

    @staticmethod
    def _is_response_format_unsupported(exc: Exception) -> bool:
        if not isinstance(exc, LLMGatewayError):
            return False
        text = str(exc).lower()
        hints = (
            "response_format",
            "json_object",
            "invalid_request_error",
            "unsupported",
            "not support",
            "not supported",
        )
        return any(hint in text for hint in hints)

    @staticmethod
    def _extract_json_object(content: str) -> dict[str, Any]:
        raw = (content or "").strip()
        if not raw:
            raise json.JSONDecodeError("empty model content", raw, 0)

        candidates: list[str] = [raw]
        for block in re.findall(r"```(?:json)?\s*(.*?)```", raw, flags=re.IGNORECASE | re.DOTALL):
            candidates.append(block.strip())

        left = raw.find("{")
        right = raw.rfind("}")
        if left != -1 and right != -1 and right > left:
            candidates.append(raw[left : right + 1].strip())

        seen: set[str] = set()
        for item in candidates:
            if not item or item in seen:
                continue
            seen.add(item)
            try:
                parsed = json.loads(item)
            except json.JSONDecodeError:
                continue
            if isinstance(parsed, dict):
                return parsed
        raise json.JSONDecodeError("no valid json object found", raw, 0)

    def planner(
        self,
        scene: str,
        user_message: str,
        context: dict[str, Any],
        evidence: list[dict[str, Any]],
    ) -> dict[str, Any]:
        messages = build_planner_messages(scene, user_message, context, evidence)
        return self._call_strict_json(messages, validate_planner_output, temperature=0.1)

    def tool_planner(
        self,
        scene: str,
        user_message: str,
        context: dict[str, Any],
        tool_catalog: list[dict[str, Any]],
    ) -> dict[str, Any]:
        messages = build_tool_planner_messages(scene, user_message, context, tool_catalog)
        out = self._call_strict_json(messages, validate_tool_plan_output, temperature=0.0)
        allowed = {str(item.get("name") or "") for item in tool_catalog if isinstance(item, dict)}
        out["data"]["toolCalls"] = self._sanitize_tool_calls(out["data"].get("toolCalls"), allowed)
        return out

    @staticmethod
    def _sanitize_tool_calls(tool_calls: Any, allowed: set[str]) -> list[dict[str, Any]]:
        if not isinstance(tool_calls, list):
            return []
        out: list[dict[str, Any]] = []
        for item in tool_calls[:4]:
            if not isinstance(item, dict):
                continue
            name = str(item.get("name") or "").strip()
            if not name or name not in allowed:
                continue
            args = item.get("arguments")
            reason = str(item.get("reason") or "").strip()[:500]
            out.append(
                {
                    "name": name,
                    "arguments": args if isinstance(args, dict) else {},
                    "reason": reason or "selected by model",
                }
            )
        return out

    def tool_answer(
        self,
        scene: str,
        user_message: str,
        context: dict[str, Any],
        tool_plan: dict[str, Any],
        tool_results: list[dict[str, Any]],
    ) -> dict[str, Any]:
        messages = build_tool_answer_messages(scene, user_message, context, tool_plan, tool_results)
        return self._call_strict_json(messages, validate_tool_answer_output, temperature=0.3)

    def analyst(
        self,
        scene: str,
        user_message: str,
        context: dict[str, Any],
        evidence: list[dict[str, Any]],
        planner_result: dict[str, Any],
    ) -> dict[str, Any]:
        messages = build_analyst_messages(scene, user_message, context, evidence, planner_result)
        return self._call_strict_json(messages, validate_analyst_output, temperature=0.1)

    def coach(
        self,
        scene: str,
        user_message: str,
        context: dict[str, Any],
        evidence: list[dict[str, Any]],
        planner_result: dict[str, Any],
        analyst_result: dict[str, Any],
    ) -> dict[str, Any]:
        messages = build_coach_messages(scene, user_message, context, evidence, planner_result, analyst_result)
        return self._call_strict_json(messages, validate_coach_output, temperature=0.3)

    def reviewer(
        self,
        scene: str,
        user_message: str,
        context: dict[str, Any],
        evidence: list[dict[str, Any]],
        analyst_result: dict[str, Any],
        coach_result: dict[str, Any],
    ) -> dict[str, Any]:
        messages = build_reviewer_messages(scene, user_message, context, evidence, analyst_result, coach_result)
        return self._call_strict_json(messages, validate_reviewer_output, temperature=0.0)

    def memory_updates(
        self,
        scene: str,
        user_message: str,
        final_answer: str,
        context: dict[str, Any],
    ) -> dict[str, Any]:
        messages = build_memory_update_messages(scene, user_message, final_answer, context)
        return self._call_strict_json(messages, validate_memory_update_output, temperature=0.0)
