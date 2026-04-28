"""
Unified health agent orchestrator:
- three-layer memory
- model-driven tool routing (planner -> database tools -> final answer)
- logs and recommendation closure
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import re
import time
import uuid
from typing import Any

from services.agent_llm_gateway import AgentLLMGateway, LLMGatewayError
from services.agent_memory_service import AgentMemoryService
from services.agent_rag_service import HybridRAGService
from services.agent_tool_registry import AgentToolRegistry
from services.menu_normalizer import MenuNormalizer


@dataclass
class AgentRuntimeOptions:
    enable_db_logs: bool = True
    enable_model_console_logs: bool = True


class HealthAgentOrchestrator:
    def __init__(
        self,
        memory_service: AgentMemoryService | None = None,
        rag_service: HybridRAGService | None = None,
        llm_gateway: AgentLLMGateway | None = None,
        tool_registry: AgentToolRegistry | None = None,
        menu_normalizer: MenuNormalizer | None = None,
        runtime_options: AgentRuntimeOptions | None = None,
    ):
        self.memory_service = memory_service or AgentMemoryService()
        self.rag_service = rag_service or HybridRAGService()
        self.llm_gateway = llm_gateway or AgentLLMGateway()
        self.tool_registry = tool_registry or AgentToolRegistry()
        self.menu_normalizer = menu_normalizer or MenuNormalizer()
        self.runtime_options = runtime_options or AgentRuntimeOptions()

    def run_chat(
        self,
        user_id: str,
        user_message: str,
        session_id: str | None = None,
        scene: str = "chat",
        extra_context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        session_id = session_id or self._new_session_id()
        trace_id = str(uuid.uuid4())
        tools_used: list[str] = []
        context: dict[str, Any] = {}
        intent = self._classify_user_intent(user_message)

        if self._should_short_circuit(scene, intent):
            response = self._build_short_circuit_response(
                user_message=user_message,
                session_id=session_id,
                trace_id=trace_id,
                scene=scene,
                intent=intent,
            )
            response["answer"] = self._enforce_identity_conversation(
                answer=response.get("answer", ""),
                user_message=user_message,
                scene=scene,
            )
            self._log_tool(
                user_id,
                session_id,
                "intent_router",
                {"scene": scene, "intent": intent},
                {"shortCircuit": True},
                0,
            )
            self._persist_chat_and_recommendation(user_id, session_id, user_message, response)
            return response

        if self._should_rule_recommend(scene, intent):
            response = self._build_rule_recommendation_response(
                user_id=user_id,
                user_message=user_message,
                session_id=session_id,
                trace_id=trace_id,
                scene=scene,
            )
            response["answer"] = self._enforce_identity_conversation(
                answer=response.get("answer", ""),
                user_message=user_message,
                scene=scene,
            )
            self._log_tool(
                user_id,
                session_id,
                "intent_router",
                {"scene": scene, "intent": intent},
                {"shortCircuit": True, "mode": "rule_recommend"},
                0,
            )
            self._persist_chat_and_recommendation(user_id, session_id, user_message, response)
            return response

        if self._should_intake_recap(scene, intent):
            response = self._build_intake_recap_response(
                user_id=user_id,
                user_message=user_message,
                session_id=session_id,
                trace_id=trace_id,
                scene=scene,
            )
            self._log_tool(
                user_id,
                session_id,
                "intent_router",
                {"scene": scene, "intent": intent},
                {"shortCircuit": True, "mode": "intake_recap"},
                0,
            )
            self._persist_chat_and_recommendation(user_id, session_id, user_message, response)
            return response

        try:
            context = self.memory_service.build_memory_context(user_id)
            if extra_context:
                context["extraContext"] = extra_context
            self._log_tool(user_id, session_id, "build_memory_context", {"scene": scene}, {"ok": True, "traceId": trace_id}, 0)
            tools_used.append("build_memory_context")

            tool_catalog = self.tool_registry.list_tools()
            self._log_tool(
                user_id,
                session_id,
                "list_tools_catalog",
                {"scene": scene},
                {"toolCount": len(tool_catalog)},
                0,
            )
            tools_used.append("list_tools_catalog")

            planner = self._timed_llm_call(
                user_id,
                session_id,
                "tool_planner",
                lambda: self.llm_gateway.tool_planner(scene, user_message, context, tool_catalog),
                tools_used,
            )
            planned_tool_calls = planner["data"].get("toolCalls", [])
            executed_tool_results = self.tool_registry.execute_calls(user_id, planned_tool_calls, max_calls=4)
            for item in executed_tool_results:
                tool_name = str(item.get("name") or "unknown")
                self._log_tool(
                    user_id,
                    session_id,
                    f"db_tool_{tool_name}",
                    {"arguments": item.get("arguments", {}), "reason": item.get("reason", "")},
                    {
                        "ok": bool(item.get("ok")),
                        "rowCount": int(item.get("rowCount") or 0),
                        "error": str(item.get("error") or ""),
                    },
                    int(item.get("latencyMs") or 0),
                    status="success" if item.get("ok") else "fallback",
                )
                tools_used.append(f"db_tool_{tool_name}")

            answer_pack = self._timed_llm_call(
                user_id,
                session_id,
                "tool_answer",
                lambda: self.llm_gateway.tool_answer(
                    scene,
                    user_message,
                    context,
                    planner["data"],
                    executed_tool_results,
                ),
                tools_used,
            )
            answer_data = answer_pack["data"]

            sources = answer_data.get("sources") or []
            if not sources:
                sources = [f"tool:{x.get('name')}" for x in executed_tool_results if x.get("name")]
            if not sources:
                sources = ["model_generated"]

            raw_risk = str(answer_data.get("riskLevel") or "").strip().lower()
            if raw_risk not in {"low", "medium", "high"}:
                raw_risk = "low"
            shown_risk = (
                raw_risk
                if self._should_show_risk_level(
                    scene=scene,
                    intent=intent,
                    action_items=answer_data.get("actionItems"),
                    meal_advice=answer_data.get("mealAdvice"),
                )
                else ""
            )

            final_answer = self._enforce_identity_conversation(
                answer=answer_data["answer"],
                user_message=user_message,
                scene=scene,
            )

            response = {
                "success": True,
                "sessionId": session_id,
                "traceId": trace_id,
                "scene": scene,
                "answer": final_answer,
                "riskLevel": shown_risk,
                "actionItems": answer_data["actionItems"],
                "mealAdvice": answer_data["mealAdvice"],
                "followUp": answer_data["followUp"],
                "sources": sources,
                "toolsUsed": tools_used,
                "queryInfo": {
                    "planSummary": planner["data"].get("planSummary", ""),
                    "selectedTools": planned_tool_calls,
                    "executedTools": [
                        {
                            "name": item.get("name"),
                            "arguments": item.get("arguments", {}),
                            "ok": bool(item.get("ok")),
                            "rowCount": int(item.get("rowCount") or 0),
                            "error": str(item.get("error") or ""),
                        }
                        for item in executed_tool_results
                    ],
                },
            }
            self._log_tool(
                user_id,
                session_id,
                "final_response_pack",
                {
                    "scene": scene,
                    "traceId": trace_id,
                },
                {
                    "riskLevel": response.get("riskLevel", "low"),
                    "answer": response.get("answer", ""),
                    "followUp": response.get("followUp", []),
                    "queryInfo": response.get("queryInfo", {}),
                },
                0,
            )
            self._auto_update_long_term_memory(user_id, session_id, scene, user_message, response, context, tools_used)
            self._persist_chat_and_recommendation(user_id, session_id, user_message, response)
            return response
        except Exception as exc:
            failure_category = self._classify_failure_category(exc)
            fallback = self._deterministic_fallback(
                user_id=user_id,
                user_message=user_message,
                session_id=session_id,
                trace_id=trace_id,
                scene=scene,
                failure_category=failure_category,
                intent=intent,
            )
            fallback["answer"] = self._enforce_identity_conversation(
                answer=fallback.get("answer", ""),
                user_message=user_message,
                scene=scene,
            )
            self._log_tool(
                user_id,
                session_id,
                "run_chat_fallback",
                {"scene": scene, "intent": intent},
                {"failureCategory": failure_category},
                0,
                status="fallback",
            )
            self._auto_update_long_term_memory(user_id, session_id, scene, user_message, fallback, context, tools_used)
            self._persist_chat_and_recommendation(user_id, session_id, user_message, fallback)
            return fallback

    def run_dish_advice(
        self,
        user_id: str,
        dishes: list[dict[str, Any]],
        meal_type: str = "unknown",
        event_time: str | None = None,
        session_id: str | None = None,
    ) -> dict[str, Any]:
        event_dt = self._parse_datetime(event_time)
        dish_names = [str(item.get("dishName") or item.get("dish_name") or "").strip() for item in dishes]
        dish_names = [x for x in dish_names if x]
        user_message = f"用户刚识别到菜品：{', '.join(dish_names)}。请给出个性化健康建议。"
        extra = {"dishes": dishes, "mealType": meal_type}
        result = self.run_chat(user_id, user_message, session_id=session_id, scene="food_recognition", extra_context=extra)

        related_event_id: int | None = None
        for idx, item in enumerate(dishes):
            try:
                calories = float(self._extract_calories(item))
                from database.agent_context_dao import add_food_event

                related_event_id = add_food_event(
                    user_id=user_id,
                    source_type="yolo",
                    meal_type=meal_type,
                    recognized_name=str(item.get("dishName") or item.get("dish_name") or f"dish_{idx+1}"),
                    calories=calories,
                    event_time=event_dt,
                    confidence=float(item.get("confidence") or 0.8),
                    allergen_flags=str(item.get("allergens") or ""),
                    advice_text=str(result.get("answer") or "")[:255],
                )
            except Exception:
                continue

        try:
            if self.runtime_options.enable_db_logs:
                from database.agent_log_dao import log_recommendation

                log_recommendation(
                    user_id=user_id,
                    scene_type="food_recognition",
                    recommendation_text=str(result.get("answer") or ""),
                    risk_level=str(result.get("riskLevel") or "low"),
                    related_event_id=related_event_id,
                    reason_json={"sources": result.get("sources", []), "traceId": result.get("traceId")},
                )
        except Exception:
            pass

        result["hitAllergens"] = self._collect_allergens(dishes)
        result["relatedEventId"] = related_event_id
        return result

    def run_menu_advice(
        self,
        user_id: str,
        ocr_text: str,
        menu_items: list[str],
        meal_type: str = "unknown",
        session_id: str | None = None,
        user_message: str | None = None,
    ) -> dict[str, Any]:
        normalized = self.menu_normalizer.normalize(ocr_text=ocr_text, menu_items=menu_items)
        normalized_items = normalized.get("items", [])
        normalized_names = []
        for item in normalized_items:
            name = str(item.get("mappedDishName") or item.get("canonicalName") or "").strip()
            if name:
                normalized_names.append(name)

        message = str(user_message or "").strip()
        if not message:
            message = (
                "用户提供了菜单识别结果，请做个性化建议。"
                f"ocrText={ocr_text}; rawMenuItems={menu_items}; normalizedItems={normalized_names}"
            )
        extra = {
            "ocrText": ocr_text,
            "menuItems": menu_items,
            "normalizedItems": normalized_items,
            "mergedAllergens": normalized.get("summary", {}).get("mergedAllergens", []),
            "mealType": meal_type,
            "userMessage": str(user_message or "").strip(),
        }
        result = self.run_chat(user_id, message, session_id=session_id, scene="menu_recognition", extra_context=extra)

        related_event_ids: list[int] = []
        for item in normalized_items:
            try:
                calories = float(item.get("caloriesPer100g") or 0)
                from database.agent_context_dao import add_food_event

                event_id = add_food_event(
                    user_id=user_id,
                    source_type="ocr",
                    meal_type=meal_type,
                    recognized_name=str(item.get("canonicalName") or item.get("rawItem") or "menu_item"),
                    calories=calories,
                    event_time=datetime.now(),
                    normalized_dish_id=item.get("dishId"),
                    confidence=float(item.get("confidence") or 0.75),
                    allergen_flags=",".join(item.get("allergens", [])),
                    advice_text=str(result.get("answer") or "")[:255],
                )
                related_event_ids.append(event_id)
            except Exception:
                continue

        try:
            if self.runtime_options.enable_db_logs:
                from database.agent_log_dao import log_recommendation

                log_recommendation(
                    user_id=user_id,
                    scene_type="menu_recognition",
                    recommendation_text=str(result.get("answer") or ""),
                    risk_level=str(result.get("riskLevel") or "low"),
                    related_event_id=related_event_ids[-1] if related_event_ids else None,
                    reason_json={"sources": result.get("sources", []), "traceId": result.get("traceId")},
                )
        except Exception:
            pass
        result["parsedItems"] = normalized_items
        result["normalizedSummary"] = normalized.get("summary", {})
        result["hitAllergens"] = normalized.get("summary", {}).get("mergedAllergens", [])
        result["relatedEventIds"] = related_event_ids
        return result

    @staticmethod
    def _contains_cjk(text: str) -> bool:
        return any("\u4e00" <= ch <= "\u9fff" for ch in text)

    def _enforce_identity_conversation(self, answer: str, user_message: str, scene: str) -> str:
        text = str(answer or "").strip()
        zh = self._contains_cjk(user_message) or self._contains_cjk(text)
        if not text:
            if zh:
                return "我是你的健康助手，我在。告诉我你现在最想解决的饮食问题，我马上帮你。"
            return "I'm your nutrition assistant. Tell me your biggest food concern and I'll help right away."

        lower = text.lower()
        robot_hints = (
            "作为ai",
            "作为一个ai",
            "我是ai",
            "作为模型",
            "as an ai",
            "as a language model",
            "i am an ai",
            "当前给出保守健康建议",
        )
        if any(hint in lower for hint in robot_hints):
            if zh:
                text = (
                    "我是你的健康助手，我会按你的情况继续帮你。"
                    + re.sub(r"(作为(?:一个)?ai|我是(?:一个)?ai)[^，。]*[，。]?", "", text, flags=re.IGNORECASE)
                )
            else:
                text = (
                    "I'm your nutrition assistant and I'll keep helping you with your situation. "
                    + re.sub(r"(as an ai|i am an ai)[^,.]*[,.]?", "", text, flags=re.IGNORECASE)
                )

        if zh:
            # if not any(token in text for token in ("我", "你")):
            #     text = "我是你的健康助手，我来帮你。 " + text
            text = text.replace("个性化模型", "服务")
        else:
            lowered_text = text.lower()
            has_dialogue = lowered_text.startswith("i ") or " i " in lowered_text or " you " in lowered_text
            if not has_dialogue:
                text = "I'm your nutrition assistant. " + text
        return text.strip()

    @staticmethod
    def _extract_primary_user_question(user_message: str) -> str:
        raw = str(user_message or "").strip()
        if not raw:
            return ""

        pattern = re.compile(r"(?:用户问题|user\s*question|question)\s*[:：]\s*(.+)$", flags=re.IGNORECASE | re.DOTALL)
        matches = list(pattern.finditer(raw))
        if not matches:
            return raw

        candidate = matches[-1].group(1).strip()
        if "\n" in candidate:
            lines = [line.strip() for line in candidate.splitlines() if line.strip()]
            if lines:
                return lines[-1]
        return candidate or raw

    @staticmethod
    def _classify_user_intent(user_message: str) -> str:
        raw = HealthAgentOrchestrator._extract_primary_user_question(user_message)
        if not raw:
            return "small_talk"

        lowered = raw.lower()
        compact = re.sub(r"[\s\.,!?，。！？、:：;；~～`'\"“”‘’\-_/\\]+", "", lowered)

        recommend_tokens = (
            "推荐点吃的",
            "推荐吃",
            "吃什么",
            "点什么吃",
            "推荐菜",
            "推荐点",
            "有什么好吃",
            "whatshouldieat",
            "recommend",
            "suggest",
            "whattoeat",
        )
        if any(token in compact for token in recommend_tokens):
            return "recommend_food"

        intake_recap_tokens = (
            "我今天吃啥了",
            "今天吃啥了",
            "我今天吃了什么",
            "今天吃了什么",
            "今天都吃了啥",
            "今天吃啥",
            "今天饮食记录",
            "今天摄入记录",
            "whatiatetoday",
            "whatdidieattoday",
            "todaysintake",
        )
        if any(token in compact for token in intake_recap_tokens):
            return "intake_recap"

        health_keywords = (
            "吃",
            "菜",
            "菜单",
            "饮食",
            "营养",
            "热量",
            "卡路里",
            "蛋白",
            "碳水",
            "脂肪",
            "钠",
            "盐",
            "糖",
            "减脂",
            "减肥",
            "体重",
            "过敏",
            "早餐",
            "午餐",
            "晚餐",
            "diet",
            "nutrition",
            "calorie",
            "protein",
            "carb",
            "sodium",
            "allergy",
            "food",
            "menu",
            "dish",
            "meal",
            "weight",
            "diabetes",
            "hypertension",
        )
        if any(token in raw or token in lowered or token in compact for token in health_keywords):
            return "health_query"

        thanks_tokens = ("谢谢", "多谢", "辛苦了", "thanks", "thankyou", "thx")
        greeting_tokens = ("你好", "您好", "嗨", "哈喽", "在吗", "在么", "hello", "hi", "hey")
        small_talk_tokens = ("ok", "好的", "收到", "嗯", "嗯嗯", "哈哈", "lol")

        if any(token in compact for token in thanks_tokens):
            return "thanks"
        if compact in greeting_tokens or any(compact.startswith(token) for token in greeting_tokens):
            return "greeting"
        if len(compact) <= 12 and any(token in compact for token in small_talk_tokens):
            return "small_talk"
        return "health_query"

    @staticmethod
    def _should_short_circuit(scene: str, intent: str) -> bool:
        if scene not in {"chat", "menu_recognition"}:
            return False
        return intent in {"greeting", "thanks", "small_talk"}

    @staticmethod
    def _should_rule_recommend(scene: str, intent: str) -> bool:
        return scene in {"chat", "menu_recognition"} and intent == "recommend_food"

    @staticmethod
    def _should_intake_recap(scene: str, intent: str) -> bool:
        return scene == "chat" and intent == "intake_recap"

    def _build_intake_recap_response(
        self,
        user_id: str,
        user_message: str,
        session_id: str,
        trace_id: str,
        scene: str,
    ) -> dict[str, Any]:
        planned_tool_calls = [
            {
                "name": "query_today_intake_records",
                "arguments": {"limit": 20},
                "reason": "Need factual today's intake records",
            },
            {
                "name": "query_recent_food_events",
                "arguments": {"days": 1, "limit": 12},
                "reason": "Need today's recognized events for completeness",
            },
        ]
        executed_tool_results = self.tool_registry.execute_calls(user_id, planned_tool_calls, max_calls=4)
        intake_rows: list[dict[str, Any]] = []
        event_rows: list[dict[str, Any]] = []
        for item in executed_tool_results:
            name = str(item.get("name") or "")
            self._log_tool(
                user_id,
                session_id,
                f"db_tool_{name or 'unknown'}",
                {"arguments": item.get("arguments", {}), "reason": item.get("reason", "")},
                {
                    "ok": bool(item.get("ok")),
                    "rowCount": int(item.get("rowCount") or 0),
                    "error": str(item.get("error") or ""),
                },
                int(item.get("latencyMs") or 0),
                status="success" if item.get("ok") else "fallback",
            )
            data = item.get("data")
            rows = data if isinstance(data, list) else []
            if name == "query_today_intake_records":
                intake_rows = [row for row in rows if isinstance(row, dict)]
            elif name == "query_recent_food_events":
                event_rows = [row for row in rows if isinstance(row, dict)]

        zh = self._contains_cjk(user_message)
        if zh:
            answer = self._compose_zh_intake_recap_answer(intake_rows, event_rows)
        else:
            answer = self._compose_en_intake_recap_answer(intake_rows, event_rows)
        answer = self._enforce_identity_conversation(answer=answer, user_message=user_message, scene=scene)

        tools_used = ["intake_recap_query"] + [f"db_tool_{str(item.get('name') or 'unknown')}" for item in executed_tool_results]
        sources = [f"tool:{str(item.get('name') or 'unknown')}" for item in executed_tool_results]
        return {
            "success": True,
            "sessionId": session_id,
            "traceId": trace_id,
            "scene": scene,
            "answer": answer,
            "riskLevel": "",
            "actionItems": [],
            "mealAdvice": [],
            "followUp": ["如果你愿意，我可以继续按早餐/午餐/晚餐帮你整理。"] if zh else ["If you want, I can organize this by breakfast/lunch/dinner."],
            "sources": sources,
            "toolsUsed": tools_used,
            "queryInfo": {
                "planSummary": "deterministic_intake_recap",
                "selectedTools": planned_tool_calls,
                "executedTools": [
                    {
                        "name": item.get("name"),
                        "arguments": item.get("arguments", {}),
                        "ok": bool(item.get("ok")),
                        "rowCount": int(item.get("rowCount") or 0),
                        "error": str(item.get("error") or ""),
                    }
                    for item in executed_tool_results
                ],
            },
        }

    @staticmethod
    def _compose_zh_intake_recap_answer(intake_rows: list[dict[str, Any]], event_rows: list[dict[str, Any]]) -> str:
        if not intake_rows and not event_rows:
            return "我还没查到你今天的进食记录。你可以直接发菜名，我马上帮你补记并继续分析。"

        parts: list[str] = ["我帮你查了今天的记录："]
        if intake_rows:
            names: list[str] = []
            total_calorie = 0.0
            for row in intake_rows[:8]:
                name = str(row.get("foodName") or "").strip()
                if name:
                    names.append(name)
                total_calorie += float(row.get("calorie") or 0)
            if names:
                parts.append(f"你手动记录了：{'、'.join(names)}。")
            if total_calorie > 0:
                parts.append(f"这些手动记录合计约 {round(total_calorie, 1)} 千卡。")
        else:
            parts.append("今天还没有手动摄入记录。")

        if event_rows:
            recognized_names: list[str] = []
            for row in event_rows[:6]:
                name = str(row.get("recognizedName") or "").strip()
                if name and name not in recognized_names:
                    recognized_names.append(name)
            if recognized_names:
                parts.append(f"系统识别到的菜品有：{'、'.join(recognized_names)}。")
                parts.append("这部分可能包含浏览/识别记录，不一定都代表实际摄入。")
        return " ".join(parts)

    @staticmethod
    def _compose_en_intake_recap_answer(intake_rows: list[dict[str, Any]], event_rows: list[dict[str, Any]]) -> str:
        if not intake_rows and not event_rows:
            return "I couldn't find your intake records for today yet. Send dish names and I'll log and summarize them for you."

        parts: list[str] = ["I checked your records for today:"]
        if intake_rows:
            names: list[str] = []
            total_calorie = 0.0
            for row in intake_rows[:8]:
                name = str(row.get("foodName") or "").strip()
                if name:
                    names.append(name)
                total_calorie += float(row.get("calorie") or 0)
            if names:
                parts.append(f"Your manual records include: {', '.join(names)}.")
            if total_calorie > 0:
                parts.append(f"Estimated calories from manual records: {round(total_calorie, 1)} kcal.")
        else:
            parts.append("There are no manual intake records yet today.")

        if event_rows:
            recognized_names: list[str] = []
            for row in event_rows[:6]:
                name = str(row.get("recognizedName") or "").strip()
                if name and name not in recognized_names:
                    recognized_names.append(name)
            if recognized_names:
                parts.append(f"System-recognized dishes: {', '.join(recognized_names)}.")
                parts.append("These may include browsing/recognition events and may not all be actual intake.")
        return " ".join(parts)

    @staticmethod
    def _should_show_risk_level(
        scene: str,
        intent: str,
        action_items: Any | None = None,
        meal_advice: Any | None = None,
    ) -> bool:
        if intent in {"greeting", "thanks", "small_talk", "recommend_food", "intake_recap"}:
            return False
        has_action = isinstance(action_items, list) and len(action_items) > 0
        has_meal_advice = isinstance(meal_advice, list) and len(meal_advice) > 0
        if scene == "chat" and not (has_action or has_meal_advice):
            return False
        return True

    def _build_short_circuit_response(
        self,
        user_message: str,
        session_id: str,
        trace_id: str,
        scene: str,
        intent: str,
    ) -> dict[str, Any]:
        zh = self._contains_cjk(user_message)

        if zh:
            if scene == "menu_recognition":
                if intent == "thanks":
                    answer = "不客气，我是你的健康助手，我在这。你把候选菜名发我，我直接帮你选。"
                else:
                    answer = "你好呀，我是你的健康助手，我在。你把菜单或菜名发我，我来帮你挑。"
            else:
                if intent == "thanks":
                    answer = "不客气，我是你的健康助手，很高兴帮到你。你想吃什么方向，我都可以给你建议。"
                else:
                    answer = "你好呀，我是你的健康助手，我在。你想吃什么、或者最近在纠结哪一餐？"
        else:
            if scene == "menu_recognition":
                if intent == "thanks":
                    answer = "You're welcome. I'm your nutrition assistant. Send candidate dishes and I can help you pick quickly."
                else:
                    answer = "Hi, I'm your nutrition assistant. Share your menu text or dish names, and I'll help you choose."
            else:
                if intent == "thanks":
                    answer = "You're welcome. I'm your nutrition assistant. Tell me your current food concern and I can help."
                else:
                    answer = "Hi, I'm your nutrition assistant. Tell me your food or nutrition question and I'll help."

        return {
            "success": True,
            "sessionId": session_id,
            "traceId": trace_id,
            "scene": scene,
            "answer": answer,
            "riskLevel": "",
            "actionItems": [],
            "mealAdvice": [],
            "followUp": [],
            "sources": ["intent_short_circuit"],
            "toolsUsed": ["intent_short_circuit"],
        }

    def _build_rule_recommendation_response(
        self,
        user_id: str,
        user_message: str,
        session_id: str,
        trace_id: str,
        scene: str,
    ) -> dict[str, Any]:
        zh = self._contains_cjk(user_message)
        candidates = self._query_recommendation_candidates(limit=5)
        if zh:
            dish_line = "、".join(f"{item['name']}({item['calorie']}kcal/100g)" for item in candidates[:4])
            answer = (
                "可以呀，我先给你几道相对轻负担、日常好点的："
                f"{dish_line}。"
                "如果你说下偏肉还是偏素，我可以再缩到2道。"
            )
            follow_up = ["告诉我你现在是午餐还是晚餐，我会按餐次再细化。"]
        else:
            dish_line = ", ".join(f"{item['name']} ({item['calorie']} kcal/100g)" for item in candidates[:4])
            answer = (
                f"Sure. Try these lighter options first: {dish_line}. "
                "If you share your meal context, I can narrow it down further."
            )
            follow_up = []
        return {
            "success": True,
            "sessionId": session_id,
            "traceId": trace_id,
            "scene": scene,
            "answer": answer,
            "riskLevel": "",
            "actionItems": [],
            "mealAdvice": [],
            "followUp": follow_up,
            "sources": ["rule_dish_recommendation"],
            "toolsUsed": ["rule_dish_recommendation"],
        }

    @staticmethod
    def _fallback_recommendation_candidates() -> list[dict[str, Any]]:
        return [
            {"name": "清蒸鲈鱼", "calorie": 116.0},
            {"name": "清炒菠菜", "calorie": 42.1},
            {"name": "白菜豆腐锅", "calorie": 35.0},
            {"name": "西红柿鸡蛋", "calorie": 90.0},
            {"name": "炒西兰花", "calorie": 63.4},
        ]

    def _query_recommendation_candidates(self, limit: int = 5) -> list[dict[str, Any]]:
        try:
            from database.db_connection import get_db_connection

            with get_db_connection() as conn:
                with conn.cursor() as cursor:
                    sql = """
                        SELECT dish_name, calories_per_100g
                        FROM dishes
                        WHERE calories_per_100g > 0
                          AND calories_per_100g <= 260
                        ORDER BY
                          CASE
                            WHEN dish_name REGEXP '蒸|炖|清炒|西兰花|菠菜|豆腐|鱼|鸡蛋|汤|白菜|番茄'
                            THEN 0 ELSE 1
                          END,
                          calories_per_100g ASC
                        LIMIT %s
                    """
                    cursor.execute(sql, (max(limit * 2, 10),))
                    rows = cursor.fetchall()
            out: list[dict[str, Any]] = []
            seen: set[str] = set()
            for row in rows:
                name = str(row.get("dish_name") or "").strip()
                if not name or name in seen:
                    continue
                seen.add(name)
                out.append({"name": name, "calorie": round(float(row.get("calories_per_100g") or 0), 1)})
                if len(out) >= limit:
                    break
            if out:
                return out
        except Exception:
            pass
        return self._fallback_recommendation_candidates()[:limit]

    @staticmethod
    def _classify_failure_category(exc: Exception) -> str:
        text = str(exc).lower()
        if isinstance(exc, LLMGatewayError):
            if "response_format" in text:
                return "llm_response_format"
            if "schema" in text or "json" in text:
                return "llm_schema"
            if any(token in text for token in ("timeout", "connect", "connection", "502", "503", "504")):
                return "llm_transport"
            return "llm_runtime"

        if any(
            token in text
            for token in (
                "build_memory_context",
                "agent_memory",
                "user_health_daily_summary",
                "user_food_events",
                "pymysql",
                "mysql",
                "no such table",
                "unknown column",
            )
        ):
            return "context"
        if any(token in text for token in ("hybrid_retrieve", "agent_knowledge", "search_knowledge", "rag")):
            return "retrieval"
        if "schema" in text or "json" in text:
            return "schema"
        return "unknown_runtime"

    def _timed_llm_call(
        self,
        user_id: str,
        session_id: str,
        step_name: str,
        func: Any,
        tools_used: list[str],
    ) -> dict[str, Any]:
        start = time.time()
        out = func()
        latency = int((time.time() - start) * 1000)
        data = out.get("data") if isinstance(out, dict) else {}
        raw = out.get("raw") if isinstance(out, dict) else {}
        request_payload = out.get("request") if isinstance(out, dict) else {}
        raw_content = out.get("rawContent") if isinstance(out, dict) else ""
        meta = out.get("meta") if isinstance(out, dict) else {}
        usage = raw.get("usage") if isinstance(raw, dict) else {}
        log_payload = {
            "ok": True,
            "request": request_payload,
            "rawContent": raw_content,
            "data": data,
            "meta": meta,
        }
        if isinstance(usage, dict) and usage:
            log_payload["usage"] = usage
        if step_name == "tool_answer" and isinstance(data, dict):
            log_payload["answerPreview"] = str(data.get("answer") or "")[:500]
        self._print_model_exchange(
            step_name=step_name,
            request_payload=request_payload,
            raw_content=str(raw_content or ""),
            parsed_data=data if isinstance(data, dict) else {},
            latency_ms=latency,
            meta=meta if isinstance(meta, dict) else {},
        )
        self._log_tool(
            user_id,
            session_id,
            f"llm_{step_name}",
            {"step": step_name, "request": request_payload},
            log_payload,
            latency,
        )
        tools_used.append(f"llm_{step_name}")
        return out

    def _print_model_exchange(
        self,
        step_name: str,
        request_payload: dict[str, Any],
        raw_content: str,
        parsed_data: dict[str, Any],
        latency_ms: int,
        meta: dict[str, Any] | None = None,
    ) -> None:
        if not self.runtime_options.enable_model_console_logs:
            return
        try:
            print(f"\n[MODEL-EXCHANGE] step={step_name} latencyMs={latency_ms}")
            if meta:
                print(f"[MODEL-EXCHANGE] meta={meta}")
            print(f"[MODEL-EXCHANGE] request={request_payload}")
            print(f"[MODEL-EXCHANGE] rawContent={raw_content}")
            print(f"[MODEL-EXCHANGE] parsedData={parsed_data}")
            print("[MODEL-EXCHANGE] end\n")
        except Exception:
            pass

    def _log_tool(
        self,
        user_id: str,
        session_id: str,
        tool_name: str,
        tool_input: Any,
        tool_output: Any,
        latency_ms: int,
        status: str = "success",
    ) -> None:
        if not self.runtime_options.enable_db_logs:
            return
        try:
            from database.agent_log_dao import log_tool_call

            log_tool_call(
                user_id=user_id,
                session_id=session_id,
                tool_name=tool_name,
                tool_input=tool_input,
                tool_output=tool_output,
                status=status,
                latency_ms=latency_ms,
            )
        except Exception:
            pass

    def _persist_chat_and_recommendation(
        self,
        user_id: str,
        session_id: str,
        user_message: str,
        response: dict[str, Any],
    ) -> None:
        if not self.runtime_options.enable_db_logs:
            return
        try:
            from database.agent_log_dao import log_chat

            log_chat(
                user_id=user_id,
                session_id=session_id,
                query_text=user_message,
                tools_used=response.get("toolsUsed", []),
                sources=response.get("sources", []),
                answer_text=str(response.get("answer") or ""),
                cost=0.0,
            )
        except Exception:
            pass

    @staticmethod
    def _new_session_id() -> str:
        return f"s_{uuid.uuid4().hex[:16]}"

    @staticmethod
    def _parse_datetime(raw: str | None) -> datetime:
        if not raw:
            return datetime.now()
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"):
            try:
                return datetime.strptime(raw, fmt)
            except ValueError:
                continue
        return datetime.now()

    @staticmethod
    def _extract_calories(dish: dict[str, Any]) -> float:
        val = dish.get("calories") or dish.get("calorie") or 0
        if isinstance(val, (int, float)):
            return float(val)
        text = str(val)
        filtered = "".join(ch for ch in text if ch.isdigit() or ch == ".")
        return float(filtered) if filtered else 0.0

    @staticmethod
    def _collect_allergens(dishes: list[dict[str, Any]]) -> list[str]:
        out: list[str] = []
        for dish in dishes:
            raw = str(dish.get("allergens") or "")
            for token in [x.strip() for x in raw.split("、") if x.strip()]:
                out.append(token)
            for token in [x.strip() for x in raw.split(",") if x.strip()]:
                out.append(token)
        dedup: list[str] = []
        for item in out:
            if item not in dedup:
                dedup.append(item)
        return dedup

    @staticmethod
    def _build_retrieval_query(user_message: str, extra_context: dict[str, Any] | None) -> str:
        parts = [user_message]
        if extra_context:
            if "menuItems" in extra_context:
                parts.extend(str(x) for x in extra_context.get("menuItems") or [])
            if "normalizedItems" in extra_context:
                for item in extra_context.get("normalizedItems") or []:
                    parts.append(str(item.get("mappedDishName") or item.get("canonicalName") or ""))
            if "dishes" in extra_context:
                for d in extra_context.get("dishes") or []:
                    name = d.get("dishName") or d.get("dish_name")
                    if name:
                        parts.append(str(name))
        return " ".join(part for part in parts if part)

    def _auto_update_long_term_memory(
        self,
        user_id: str,
        session_id: str,
        scene: str,
        user_message: str,
        response: dict[str, Any],
        context: dict[str, Any],
        tools_used: list[str],
    ) -> None:
        updates: list[dict[str, Any]] = []
        try:
            llm_out = self._timed_llm_call(
                user_id=user_id,
                session_id=session_id,
                step_name="memory_updates",
                func=lambda: self.llm_gateway.memory_updates(
                    scene=scene,
                    user_message=user_message,
                    final_answer=str(response.get("answer") or ""),
                    context=context,
                ),
                tools_used=tools_used,
            )
            updates = llm_out.get("data", {}).get("memoryUpdates", [])
        except Exception as exc:
            updates = self._heuristic_memory_updates(scene, user_message, response, context)
            self._log_tool(
                user_id,
                session_id,
                "heuristic_memory_updates",
                {"scene": scene},
                {"updateCount": len(updates), "fallbackReason": str(exc)[:120]},
                0,
                status="fallback",
            )
            tools_used.append("heuristic_memory_updates")

        if not updates:
            return

        collapsed: dict[str, dict[str, Any]] = {}
        for item in updates[:12]:
            key = self._sanitize_memory_key(str(item.get("memoryKey") or ""))
            value = str(item.get("memoryValue") or "").strip()[:255]
            if not key or not value:
                continue
            confidence = float(item.get("confidence") or 0.5)
            confidence = max(0.05, min(confidence, 1.0))
            existed = collapsed.get(key)
            if not existed or confidence > existed["confidence"]:
                collapsed[key] = {"memoryKey": key, "memoryValue": value, "confidence": confidence}

        if not collapsed:
            return

        try:
            from database.agent_memory_dao import upsert_user_long_term_memory

            for item in collapsed.values():
                upsert_user_long_term_memory(
                    user_id=user_id,
                    memory_key=item["memoryKey"],
                    memory_value=item["memoryValue"],
                    confidence=item["confidence"],
                )
        except Exception:
            pass

    @staticmethod
    def _sanitize_memory_key(raw_key: str) -> str:
        key = raw_key.strip().lower().replace("-", "_").replace(" ", "_")
        key = re.sub(r"[^a-z0-9_]", "", key)
        if not key:
            return ""
        if len(key) > 100:
            key = key[:100]
        return key

    def _heuristic_memory_updates(
        self,
        scene: str,
        user_message: str,
        response: dict[str, Any],
        context: dict[str, Any],
    ) -> list[dict[str, Any]]:
        text = f"{user_message} {response.get('answer', '')}"
        updates: list[dict[str, Any]] = []

        if any(token in text for token in ["减脂", "减肥", "控体重"]):
            updates.append(
                {
                    "memoryKey": "goal_focus",
                    "memoryValue": "用户长期关注减脂与体重控制",
                    "confidence": 0.86,
                    "reason": "用户多次讨论减脂和体重控制",
                }
            )
        if any(token in text for token in ["控糖", "糖尿病", "升糖", "低GI"]):
            updates.append(
                {
                    "memoryKey": "risk_pattern",
                    "memoryValue": "需要优先控制糖负荷并关注餐后波动",
                    "confidence": 0.84,
                    "reason": "对话强调控糖相关策略",
                }
            )
        if any(token in text for token in ["高血压", "低盐", "钠", "重口味"]):
            updates.append(
                {
                    "memoryKey": "risk_pattern_sodium",
                    "memoryValue": "存在高钠饮食风险，需要持续限盐提醒",
                    "confidence": 0.82,
                    "reason": "对话与建议持续涉及钠摄入管理",
                }
            )
        if any(token in text for token in ["夜宵", "熬夜", "晚上", "晚间学习"]):
            updates.append(
                {
                    "memoryKey": "trigger_pattern_night_snack",
                    "memoryValue": "夜间场景容易触发额外进食或加餐",
                    "confidence": 0.76,
                    "reason": "多次出现晚间饮食触发词",
                }
            )
        if any(token in text for token in ["简短", "直接", "要点", "别太长"]):
            updates.append(
                {
                    "memoryKey": "preferred_advice_style",
                    "memoryValue": "偏好短句、直接、可执行建议",
                    "confidence": 0.72,
                    "reason": "用户显式表达回答风格偏好",
                }
            )

        allergens = response.get("hitAllergens") or []
        if isinstance(allergens, list) and allergens:
            updates.append(
                {
                    "memoryKey": "allergen_risk",
                    "memoryValue": f"近期高频命中过敏原：{','.join(str(x) for x in allergens[:5])}",
                    "confidence": 0.69,
                    "reason": "菜单/菜品解析命中过敏原信息",
                }
            )

        weekly_memory = context.get("weeklyMemory", {})
        top_risks = weekly_memory.get("topRiskFlags") or []
        if top_risks:
            updates.append(
                {
                    "memoryKey": "weekly_risk_pattern",
                    "memoryValue": f"近7天高频风险：{','.join(str(x) for x in top_risks[:4])}",
                    "confidence": 0.7,
                    "reason": "来自7天摘要趋势",
                }
            )

        if scene == "menu_recognition":
            updates.append(
                {
                    "memoryKey": "menu_scene_behavior",
                    "memoryValue": "用户存在菜单场景下的即时健康决策需求",
                    "confidence": 0.66,
                    "reason": "近期出现菜单识别决策场景",
                }
            )

        return updates

    def _deterministic_fallback(
        self,
        user_id: str,
        user_message: str,
        session_id: str,
        trace_id: str,
        scene: str,
        failure_category: str,
        intent: str,
    ) -> dict[str, Any]:
        zh = self._contains_cjk(user_message)
        is_small_talk = intent in {"greeting", "thanks", "small_talk"}

        if zh and is_small_talk:
            answer = "我在的，我是你的健康助手。刚才状态有点波动，但我们可以继续正常聊。你现在想吃什么方向？"
            action_items = []
            follow_up = []
            risk_level = ""
        elif zh and intent == "recommend_food":
            candidates = self._query_recommendation_candidates(limit=4)
            dish_line = "、".join(f"{item['name']}({item['calorie']}kcal/100g)" for item in candidates)
            answer = (
                "可以，我先给你几道相对轻负担的选择："
                f"{dish_line}。"
                "你说下偏肉还是偏素，我再给你定两道最合适的。"
            )
            action_items = []
            follow_up = []
            risk_level = ""
        elif zh:
            answer = (
                "抱歉，我刚才状态有点波动。先给你一个稳妥建议："
                "先选清蒸/炖煮和蔬菜占比高的菜，避开油炸和重口味，主食先半份。"
            )
            action_items = [
                {"title": "下一餐减盐", "when": "today", "how": "少酱料少汤底", "priority": "p1"},
                {"title": "补充蔬菜", "when": "next_meal", "how": "至少半盘非淀粉蔬菜", "priority": "p1"},
            ]
            follow_up = ["如果你愿意，发具体菜名给我，我会再做一次针对性建议。"]
            risk_level = "medium"
        elif is_small_talk:
            answer = "I'm here, your nutrition assistant. I'm a bit unstable right now, but send menu text or dish names and I'll help right away."
            action_items = []
            follow_up = []
            risk_level = ""
        elif intent == "recommend_food":
            candidates = self._query_recommendation_candidates(limit=4)
            dish_line = ", ".join(f"{item['name']} ({item['calorie']} kcal/100g)" for item in candidates)
            answer = f"Sure. Try these options first: {dish_line}. Tell me your preference and I can narrow it to two."
            action_items = []
            follow_up = []
            risk_level = ""
        else:
            answer = (
                "I'm your nutrition assistant, and I can't generate personalized guidance right now. Here is a safe baseline: "
                "reduce high-salt/high-sugar/fried foods, keep vegetables plus lean protein in each meal, "
                "and keep dinner carbs moderate."
            )
            action_items = [
                {"title": "Lower sodium next meal", "when": "today", "how": "Use less sauce and soup base", "priority": "p1"},
                {"title": "Add vegetables", "when": "next_meal", "how": "At least half a plate of non-starchy vegetables", "priority": "p1"},
            ]
            follow_up = ["If you share exact dishes, I can retry with targeted suggestions."]
            risk_level = "medium"

        return {
            "success": True,
            "sessionId": session_id,
            "traceId": trace_id,
            "scene": scene,
            "answer": answer,
            "riskLevel": risk_level,
            "actionItems": action_items,
            "mealAdvice": [],
            "followUp": follow_up,
            "sources": [f"fallback_{failure_category}", "fallback_rule_based"],
            "toolsUsed": ["deterministic_fallback", f"fallback_{failure_category}"],
            "debugError": failure_category,
        }
