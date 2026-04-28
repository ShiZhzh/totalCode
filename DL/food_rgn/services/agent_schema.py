"""
Strict schema validators for all agent LLM outputs.
"""
from __future__ import annotations

from typing import Any


class SchemaValidationError(ValueError):
    pass


def _expect_type(value: Any, expected_type: type, path: str) -> None:
    if not isinstance(value, expected_type):
        raise SchemaValidationError(f"{path} must be {expected_type.__name__}")


def _expect_non_empty_str(value: Any, path: str, max_len: int | None = None) -> None:
    _expect_type(value, str, path)
    if not value.strip():
        raise SchemaValidationError(f"{path} must be non-empty string")
    if max_len is not None and len(value) > max_len:
        raise SchemaValidationError(f"{path} exceeds max length {max_len}")


def _expect_enum(value: Any, path: str, allowed: set[str]) -> None:
    _expect_type(value, str, path)
    if value not in allowed:
        raise SchemaValidationError(f"{path} must be one of {sorted(allowed)}")


def _expect_list(value: Any, path: str) -> None:
    _expect_type(value, list, path)


def _expect_number_between(value: Any, path: str, min_value: float, max_value: float) -> None:
    if not isinstance(value, (int, float)):
        raise SchemaValidationError(f"{path} must be number")
    if float(value) < min_value or float(value) > max_value:
        raise SchemaValidationError(f"{path} must be between {min_value} and {max_value}")


def validate_planner_output(payload: dict[str, Any]) -> dict[str, Any]:
    required = {"intent", "tasks", "neededTools", "riskFocus", "responseStyle"}
    _expect_required_keys(payload, required, "planner")
    _expect_non_empty_str(payload["intent"], "planner.intent", 400)
    _expect_list(payload["tasks"], "planner.tasks")
    _expect_list(payload["neededTools"], "planner.neededTools")
    _expect_list(payload["riskFocus"], "planner.riskFocus")
    _expect_non_empty_str(payload["responseStyle"], "planner.responseStyle", 100)
    for idx, item in enumerate(payload["tasks"]):
        _expect_non_empty_str(item, f"planner.tasks[{idx}]", 200)
    for idx, item in enumerate(payload["neededTools"]):
        _expect_non_empty_str(item, f"planner.neededTools[{idx}]", 100)
    for idx, item in enumerate(payload["riskFocus"]):
        _expect_non_empty_str(item, f"planner.riskFocus[{idx}]", 120)
    return payload


def validate_tool_plan_output(payload: dict[str, Any]) -> dict[str, Any]:
    required = {"planSummary", "toolCalls"}
    _expect_required_keys(payload, required, "tool_plan")
    _expect_non_empty_str(payload["planSummary"], "tool_plan.planSummary", 1200)
    _expect_list(payload["toolCalls"], "tool_plan.toolCalls")
    for idx, item in enumerate(payload["toolCalls"]):
        _expect_type(item, dict, f"tool_plan.toolCalls[{idx}]")
        _expect_required_keys(item, {"name", "arguments", "reason"}, f"tool_plan.toolCalls[{idx}]")
        _expect_non_empty_str(item["name"], f"tool_plan.toolCalls[{idx}].name", 120)
        _expect_type(item["arguments"], dict, f"tool_plan.toolCalls[{idx}].arguments")
        _expect_non_empty_str(item["reason"], f"tool_plan.toolCalls[{idx}].reason", 500)
    return payload


def validate_analyst_output(payload: dict[str, Any]) -> dict[str, Any]:
    required = {"riskLevel", "findings", "evidenceSources", "contraindications", "personalizationNotes"}
    _expect_required_keys(payload, required, "analyst")
    _expect_enum(payload["riskLevel"], "analyst.riskLevel", {"low", "medium", "high"})
    _expect_list(payload["findings"], "analyst.findings")
    _expect_list(payload["evidenceSources"], "analyst.evidenceSources")
    _expect_list(payload["contraindications"], "analyst.contraindications")
    _expect_non_empty_str(payload["personalizationNotes"], "analyst.personalizationNotes", 1200)

    for idx, finding in enumerate(payload["findings"]):
        _expect_type(finding, dict, f"analyst.findings[{idx}]")
        _expect_required_keys(finding, {"issue", "evidence", "severity"}, f"analyst.findings[{idx}]")
        _expect_non_empty_str(finding["issue"], f"analyst.findings[{idx}].issue", 300)
        _expect_non_empty_str(finding["evidence"], f"analyst.findings[{idx}].evidence", 500)
        _expect_enum(finding["severity"], f"analyst.findings[{idx}].severity", {"low", "medium", "high"})

    for idx, source in enumerate(payload["evidenceSources"]):
        _expect_non_empty_str(source, f"analyst.evidenceSources[{idx}]", 200)
    for idx, item in enumerate(payload["contraindications"]):
        _expect_non_empty_str(item, f"analyst.contraindications[{idx}]", 200)
    return payload


def validate_tool_answer_output(payload: dict[str, Any]) -> dict[str, Any]:
    required = {"answer", "riskLevel", "actionItems", "mealAdvice", "followUp", "sources"}
    _expect_required_keys(payload, required, "tool_answer")
    _expect_non_empty_str(payload["answer"], "tool_answer.answer", 2400)
    _expect_enum(payload["riskLevel"], "tool_answer.riskLevel", {"low", "medium", "high"})
    _expect_list(payload["actionItems"], "tool_answer.actionItems")
    _expect_list(payload["mealAdvice"], "tool_answer.mealAdvice")
    _expect_list(payload["followUp"], "tool_answer.followUp")
    _expect_list(payload["sources"], "tool_answer.sources")

    for idx, item in enumerate(payload["actionItems"]):
        _expect_type(item, dict, f"tool_answer.actionItems[{idx}]")
        _expect_required_keys(item, {"title", "when", "how", "priority"}, f"tool_answer.actionItems[{idx}]")
        _expect_non_empty_str(item["title"], f"tool_answer.actionItems[{idx}].title", 200)
        _expect_non_empty_str(item["when"], f"tool_answer.actionItems[{idx}].when", 120)
        _expect_non_empty_str(item["how"], f"tool_answer.actionItems[{idx}].how", 400)
        _expect_enum(item["priority"], f"tool_answer.actionItems[{idx}].priority", {"p1", "p2", "p3"})

    for idx, item in enumerate(payload["mealAdvice"]):
        _expect_type(item, dict, f"tool_answer.mealAdvice[{idx}]")
        _expect_required_keys(item, {"meal", "dos", "donts", "alternatives"}, f"tool_answer.mealAdvice[{idx}]")
        _expect_non_empty_str(item["meal"], f"tool_answer.mealAdvice[{idx}].meal", 50)
        _expect_list(item["dos"], f"tool_answer.mealAdvice[{idx}].dos")
        _expect_list(item["donts"], f"tool_answer.mealAdvice[{idx}].donts")
        _expect_list(item["alternatives"], f"tool_answer.mealAdvice[{idx}].alternatives")

    for idx, item in enumerate(payload["followUp"]):
        _expect_non_empty_str(item, f"tool_answer.followUp[{idx}]", 200)
    for idx, item in enumerate(payload["sources"]):
        _expect_non_empty_str(item, f"tool_answer.sources[{idx}]", 200)
    return payload


def validate_coach_output(payload: dict[str, Any]) -> dict[str, Any]:
    required = {"summary", "riskLevel", "actionItems", "mealAdvice", "followUp"}
    _expect_required_keys(payload, required, "coach")
    _expect_non_empty_str(payload["summary"], "coach.summary", 1200)
    _expect_enum(payload["riskLevel"], "coach.riskLevel", {"low", "medium", "high"})
    _expect_list(payload["actionItems"], "coach.actionItems")
    _expect_list(payload["mealAdvice"], "coach.mealAdvice")
    _expect_list(payload["followUp"], "coach.followUp")

    for idx, item in enumerate(payload["actionItems"]):
        _expect_type(item, dict, f"coach.actionItems[{idx}]")
        _expect_required_keys(item, {"title", "when", "how", "priority"}, f"coach.actionItems[{idx}]")
        _expect_non_empty_str(item["title"], f"coach.actionItems[{idx}].title", 200)
        _expect_non_empty_str(item["when"], f"coach.actionItems[{idx}].when", 120)
        _expect_non_empty_str(item["how"], f"coach.actionItems[{idx}].how", 400)
        _expect_enum(item["priority"], f"coach.actionItems[{idx}].priority", {"p1", "p2", "p3"})

    for idx, item in enumerate(payload["mealAdvice"]):
        _expect_type(item, dict, f"coach.mealAdvice[{idx}]")
        _expect_required_keys(item, {"meal", "dos", "donts", "alternatives"}, f"coach.mealAdvice[{idx}]")
        _expect_non_empty_str(item["meal"], f"coach.mealAdvice[{idx}].meal", 50)
        _expect_list(item["dos"], f"coach.mealAdvice[{idx}].dos")
        _expect_list(item["donts"], f"coach.mealAdvice[{idx}].donts")
        _expect_list(item["alternatives"], f"coach.mealAdvice[{idx}].alternatives")

    for idx, item in enumerate(payload["followUp"]):
        _expect_non_empty_str(item, f"coach.followUp[{idx}]", 200)
    return payload


def validate_reviewer_output(payload: dict[str, Any]) -> dict[str, Any]:
    required = {"approved", "finalAnswer", "finalRiskLevel", "safetyChecks", "evidenceSources"}
    _expect_required_keys(payload, required, "reviewer")
    _expect_type(payload["approved"], bool, "reviewer.approved")
    _expect_non_empty_str(payload["finalAnswer"], "reviewer.finalAnswer", 2000)
    _expect_enum(payload["finalRiskLevel"], "reviewer.finalRiskLevel", {"low", "medium", "high"})
    _expect_list(payload["safetyChecks"], "reviewer.safetyChecks")
    _expect_list(payload["evidenceSources"], "reviewer.evidenceSources")
    for idx, item in enumerate(payload["safetyChecks"]):
        _expect_non_empty_str(item, f"reviewer.safetyChecks[{idx}]", 200)
    for idx, item in enumerate(payload["evidenceSources"]):
        _expect_non_empty_str(item, f"reviewer.evidenceSources[{idx}]", 200)
    return payload


def validate_memory_update_output(payload: dict[str, Any]) -> dict[str, Any]:
    required = {"memoryUpdates"}
    _expect_required_keys(payload, required, "memory_update")
    _expect_list(payload["memoryUpdates"], "memory_update.memoryUpdates")
    for idx, item in enumerate(payload["memoryUpdates"]):
        _expect_type(item, dict, f"memory_update.memoryUpdates[{idx}]")
        _expect_required_keys(
            item,
            {"memoryKey", "memoryValue", "confidence", "reason"},
            f"memory_update.memoryUpdates[{idx}]",
        )
        _expect_non_empty_str(item["memoryKey"], f"memory_update.memoryUpdates[{idx}].memoryKey", 100)
        _expect_non_empty_str(item["memoryValue"], f"memory_update.memoryUpdates[{idx}].memoryValue", 255)
        _expect_number_between(item["confidence"], f"memory_update.memoryUpdates[{idx}].confidence", 0.0, 1.0)
        _expect_non_empty_str(item["reason"], f"memory_update.memoryUpdates[{idx}].reason", 500)
    return payload


def _expect_required_keys(payload: dict[str, Any], required_keys: set[str], root: str) -> None:
    _expect_type(payload, dict, root)
    missing = [key for key in required_keys if key not in payload]
    if missing:
        raise SchemaValidationError(f"{root} missing required keys: {missing}")
