"""
Unified Agent routes.
Old routes are untouched; this file only adds new APIs.
"""
from __future__ import annotations

import json
from typing import Any

from flask import Blueprint, jsonify, request

from services.agent_orchestrator import HealthAgentOrchestrator
from utils.common import verify_token

agent_bp = Blueprint("agent", __name__, url_prefix="/api/agent")
orchestrator = HealthAgentOrchestrator()


def _read_payload() -> dict[str, Any]:
    body = request.get_json(silent=True)
    if isinstance(body, dict):
        return body
    return dict(request.form)


def _resolve_user_id(payload: dict[str, Any]) -> str:
    token = request.headers.get("Authorization", "").replace("Bearer ", "").strip()
    if token:
        user_id = verify_token(token)
        if user_id:
            return user_id
    return str(payload.get("userId") or "").strip()


def _parse_json_array_field(payload: dict[str, Any], field_name: str) -> list[Any]:
    value = payload.get(field_name)
    if isinstance(value, list):
        return value
    if isinstance(value, str) and value.strip():
        try:
            parsed = json.loads(value)
            if isinstance(parsed, list):
                return parsed
        except json.JSONDecodeError:
            return []
    return []


@agent_bp.route("/chat", methods=["POST"])
def agent_chat():
    try:
        payload = _read_payload()
        user_id = _resolve_user_id(payload)
        message = str(payload.get("message") or "").strip()
        session_id = str(payload.get("sessionId") or "").strip() or None

        if not user_id:
            return jsonify({"success": False, "error": "缺少用户身份（Bearer Token 或 userId）"}), 400
        if not message:
            return jsonify({"success": False, "error": "请输入问题"}), 400

        result = orchestrator.run_chat(user_id=user_id, user_message=message, session_id=session_id, scene="chat")
        return jsonify(result)
    except Exception as exc:
        return jsonify({"success": False, "error": str(exc)}), 500


@agent_bp.route("/advice/from-dish", methods=["POST"])
def advice_from_dish():
    try:
        payload = _read_payload()
        user_id = _resolve_user_id(payload)
        meal_type = str(payload.get("mealType") or "unknown").strip() or "unknown"
        event_time = str(payload.get("eventTime") or "").strip() or None
        session_id = str(payload.get("sessionId") or "").strip() or None
        dishes = _parse_json_array_field(payload, "dishes")

        if not user_id:
            return jsonify({"success": False, "error": "缺少用户身份（Bearer Token 或 userId）"}), 400
        if not dishes:
            return jsonify({"success": False, "error": "缺少 dishes 列表"}), 400

        result = orchestrator.run_dish_advice(
            user_id=user_id,
            dishes=dishes,
            meal_type=meal_type,
            event_time=event_time,
            session_id=session_id,
        )
        return jsonify(result)
    except Exception as exc:
        return jsonify({"success": False, "error": str(exc)}), 500


@agent_bp.route("/advice/from-menu", methods=["POST"])
def advice_from_menu():
    try:
        payload = _read_payload()
        user_id = _resolve_user_id(payload)
        ocr_text = str(payload.get("ocrText") or "").strip()
        menu_items_raw = _parse_json_array_field(payload, "menuItems")
        menu_items = [str(item).strip() for item in menu_items_raw if str(item).strip()]
        meal_type = str(payload.get("mealType") or "unknown").strip() or "unknown"
        session_id = str(payload.get("sessionId") or "").strip() or None
        user_message = str(payload.get("message") or payload.get("userMessage") or "").strip() or None

        if not user_id:
            return jsonify({"success": False, "error": "缺少用户身份（Bearer Token 或 userId）"}), 400
        if not ocr_text and not menu_items:
            return jsonify({"success": False, "error": "缺少 ocrText 或 menuItems"}), 400

        result = orchestrator.run_menu_advice(
            user_id=user_id,
            ocr_text=ocr_text,
            menu_items=menu_items,
            meal_type=meal_type,
            session_id=session_id,
            user_message=user_message,
        )
        return jsonify(result)
    except Exception as exc:
        return jsonify({"success": False, "error": str(exc)}), 500
