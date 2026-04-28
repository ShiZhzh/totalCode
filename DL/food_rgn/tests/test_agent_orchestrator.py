import unittest

from services.agent_llm_gateway import LLMGatewayError
from services.agent_orchestrator import AgentRuntimeOptions, HealthAgentOrchestrator


class _FakeMemoryService:
    def build_memory_context(self, user_id: str, target_date=None):
        return {
            "userProfile": {"基础信息": {"用户ID": user_id}},
            "longTermMemory": [{"key": "diet_style", "value": "high sodium preference", "confidence": 0.9}],
            "weeklyMemory": {"windowDays": 7},
            "dailyMemory": {"todayIntakeCalories": 1500},
        }


class _FakeRAGService:
    def retrieve(self, query: str, top_k: int = 8):
        return [{"sourceId": "aha-sodium-limit", "score": 1.0, "snippet": "limit sodium"}]


class _FakeToolRegistry:
    def __init__(self):
        self.last_calls: list[dict] = []

    def list_tools(self):
        return [
            {"name": "query_recent_food_events", "description": "recent events", "arguments": {"days": "int"}},
            {"name": "query_recent_chat_logs", "description": "recent chats", "arguments": {"limit": "int"}},
        ]

    def execute_calls(self, user_id: str, tool_calls, max_calls: int = 4):
        self.last_calls = list(tool_calls or [])[:max_calls]
        out = []
        for item in self.last_calls:
            name = str(item.get("name") or "")
            if name == "query_recent_food_events":
                out.append(
                    {
                        "name": name,
                        "arguments": item.get("arguments", {}),
                        "reason": item.get("reason", ""),
                        "ok": True,
                        "error": "",
                        "rowCount": 1,
                        "latencyMs": 1,
                        "data": [{"mealType": "dinner", "calories": 680.0, "sodiumMg": 1100.0}],
                    }
                )
            elif name == "query_today_intake_records":
                out.append(
                    {
                        "name": name,
                        "arguments": item.get("arguments", {}),
                        "reason": item.get("reason", ""),
                        "ok": True,
                        "error": "",
                        "rowCount": 2,
                        "latencyMs": 1,
                        "data": [
                            {"foodName": "宫保鸡丁", "calorie": 388.0},
                            {"foodName": "米饭", "calorie": 116.0},
                        ],
                    }
                )
            else:
                out.append(
                    {
                        "name": name,
                        "arguments": item.get("arguments", {}),
                        "reason": item.get("reason", ""),
                        "ok": True,
                        "error": "",
                        "rowCount": 0,
                        "latencyMs": 1,
                        "data": [],
                    }
                )
        return out


class _FakeGatewaySuccess:
    def tool_planner(self, *args, **kwargs):
        return {
            "data": {
                "planSummary": "Need recent intake and sodium pattern",
                "toolCalls": [
                    {
                        "name": "query_recent_food_events",
                        "arguments": {"days": 3, "limit": 5},
                        "reason": "Need sodium trend from recent meals",
                    }
                ],
            }
        }

    def tool_answer(self, *args, **kwargs):
        return {
            "data": {
                "riskLevel": "medium",
                "answer": "今晚建议优先低盐菜，避开高盐汤底和重口调味。",
                "actionItems": [{"title": "less sauce", "when": "dinner", "how": "skip extra sauce", "priority": "p1"}],
                "mealAdvice": [{"meal": "dinner", "dos": ["vegetables"], "donts": ["processed food"], "alternatives": ["steamed fish"]}],
                "followUp": ["track tomorrow morning weight"],
                "sources": ["tool:query_recent_food_events"],
            }
        }

    def memory_updates(self, *args, **kwargs):
        return {
            "data": {
                "memoryUpdates": [
                    {
                        "memoryKey": "goal_focus",
                        "memoryValue": "长期关注控盐与体重管理",
                        "confidence": 0.8,
                        "reason": "对话稳定指向",
                    }
                ]
            }
        }


class _FakeGatewayFail:
    def tool_planner(self, *args, **kwargs):
        raise LLMGatewayError("planned failure")

    def memory_updates(self, *args, **kwargs):
        raise LLMGatewayError("planned failure")


class _FakeGatewayMustNotRun:
    def tool_planner(self, *args, **kwargs):
        raise AssertionError("LLM chain should be skipped for small-talk short circuit")

    def memory_updates(self, *args, **kwargs):
        return {"data": {"memoryUpdates": []}}


class _FakeGatewayRobotStyle:
    def tool_planner(self, *args, **kwargs):
        return {
            "data": {
                "planSummary": "none",
                "toolCalls": [],
            }
        }

    def tool_answer(self, *args, **kwargs):
        return {
            "data": {
                "riskLevel": "low",
                "answer": "作为AI，我建议你多喝水并清淡饮食。",
                "actionItems": [],
                "mealAdvice": [],
                "followUp": [],
                "sources": ["tool:none"],
            }
        }

    def memory_updates(self, *args, **kwargs):
        return {"data": {"memoryUpdates": []}}


class AgentOrchestratorTestCase(unittest.TestCase):
    def test_chat_success_path(self):
        tool_registry = _FakeToolRegistry()
        orch = HealthAgentOrchestrator(
            memory_service=_FakeMemoryService(),
            rag_service=_FakeRAGService(),
            llm_gateway=_FakeGatewaySuccess(),
            tool_registry=tool_registry,
            runtime_options=AgentRuntimeOptions(enable_db_logs=False),
        )
        out = orch.run_chat(user_id="U001", user_message="my sodium intake is high, give me a dinner plan")
        self.assertTrue(out["success"])
        self.assertEqual(out["riskLevel"], "medium")
        self.assertIn("answer", out)
        self.assertIn("toolsUsed", out)
        self.assertIn("queryInfo", out)
        self.assertEqual(out["queryInfo"]["selectedTools"][0]["name"], "query_recent_food_events")
        self.assertEqual(tool_registry.last_calls[0]["name"], "query_recent_food_events")
        self.assertIn("健康助手", out["answer"])

    def test_chat_fallback_path(self):
        orch = HealthAgentOrchestrator(
            memory_service=_FakeMemoryService(),
            rag_service=_FakeRAGService(),
            llm_gateway=_FakeGatewayFail(),
            tool_registry=_FakeToolRegistry(),
            runtime_options=AgentRuntimeOptions(enable_db_logs=False),
        )
        out = orch.run_chat(user_id="U001", user_message="my sodium intake is high, give me a dinner plan")
        self.assertTrue(out["success"])
        self.assertEqual(out["riskLevel"], "medium")
        self.assertIn("deterministic_fallback", out["toolsUsed"])
        self.assertIn("can't generate personalized guidance", out["answer"])
        self.assertNotIn("当前给出保守健康建议", out["answer"])

    def test_menu_scene_greeting_short_circuit(self):
        orch = HealthAgentOrchestrator(
            memory_service=_FakeMemoryService(),
            rag_service=_FakeRAGService(),
            llm_gateway=_FakeGatewayMustNotRun(),
            tool_registry=_FakeToolRegistry(),
            runtime_options=AgentRuntimeOptions(enable_db_logs=False),
        )
        out = orch.run_chat(user_id="U001", user_message="你好", scene="menu_recognition")
        self.assertTrue(out["success"])
        self.assertEqual(out["riskLevel"], "")
        self.assertIn("intent_short_circuit", out["toolsUsed"])
        self.assertIn("菜单", out["answer"])

    def test_chat_scene_thanks_short_circuit(self):
        orch = HealthAgentOrchestrator(
            memory_service=_FakeMemoryService(),
            rag_service=_FakeRAGService(),
            llm_gateway=_FakeGatewayMustNotRun(),
            tool_registry=_FakeToolRegistry(),
            runtime_options=AgentRuntimeOptions(enable_db_logs=False),
        )
        out = orch.run_chat(user_id="U001", user_message="谢谢", scene="chat")
        self.assertTrue(out["success"])
        self.assertEqual(out["riskLevel"], "")
        self.assertIn("intent_short_circuit", out["toolsUsed"])
        self.assertIn("不客气", out["answer"])

    def test_wrapped_message_with_user_question_greeting_short_circuit(self):
        orch = HealthAgentOrchestrator(
            memory_service=_FakeMemoryService(),
            rag_service=_FakeRAGService(),
            llm_gateway=_FakeGatewayMustNotRun(),
            tool_registry=_FakeToolRegistry(),
            runtime_options=AgentRuntimeOptions(enable_db_logs=False),
        )
        wrapped = (
            "当前页面: 首页 (main_dashboard)\n"
            "页面摘要: 当前页面:首页\n"
            "页面上下文: {}\n"
            "用户问题: 你好"
        )
        out = orch.run_chat(user_id="U001", user_message=wrapped, scene="chat")
        self.assertTrue(out["success"])
        self.assertEqual(out["riskLevel"], "")
        self.assertIn("intent_short_circuit", out["toolsUsed"])

    def test_chat_scene_recommend_food_rule_response(self):
        orch = HealthAgentOrchestrator(
            memory_service=_FakeMemoryService(),
            rag_service=_FakeRAGService(),
            llm_gateway=_FakeGatewayMustNotRun(),
            tool_registry=_FakeToolRegistry(),
            runtime_options=AgentRuntimeOptions(enable_db_logs=False),
        )
        out = orch.run_chat(user_id="U001", user_message="推荐点吃的", scene="chat")
        self.assertTrue(out["success"])
        self.assertEqual(out["riskLevel"], "")
        self.assertIn("rule_dish_recommendation", out["toolsUsed"])
        self.assertGreaterEqual(len(out["answer"]), 10)

    def test_chat_scene_intake_recap_response(self):
        orch = HealthAgentOrchestrator(
            memory_service=_FakeMemoryService(),
            rag_service=_FakeRAGService(),
            llm_gateway=_FakeGatewayMustNotRun(),
            tool_registry=_FakeToolRegistry(),
            runtime_options=AgentRuntimeOptions(enable_db_logs=False),
        )
        out = orch.run_chat(user_id="U001", user_message="我今天吃啥了？", scene="chat")
        self.assertTrue(out["success"])
        self.assertEqual(out["riskLevel"], "")
        self.assertIn("intake_recap_query", out["toolsUsed"])
        self.assertIn("今天的记录", out["answer"])
        self.assertIn("宫保鸡丁", out["answer"])
        self.assertEqual(out["actionItems"], [])

    def test_robotic_phrase_is_rewritten_to_identity_style(self):
        orch = HealthAgentOrchestrator(
            memory_service=_FakeMemoryService(),
            rag_service=_FakeRAGService(),
            llm_gateway=_FakeGatewayRobotStyle(),
            tool_registry=_FakeToolRegistry(),
            runtime_options=AgentRuntimeOptions(enable_db_logs=False),
        )
        out = orch.run_chat(user_id="U001", user_message="给我一点建议", scene="chat")
        self.assertTrue(out["success"])
        self.assertIn("健康助手", out["answer"])
        self.assertNotIn("作为AI", out["answer"])


if __name__ == "__main__":
    unittest.main()
