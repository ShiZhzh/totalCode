import unittest

from services.agent_llm_gateway import AgentLLMGateway, LLMGatewayError


def _planner_json() -> str:
    return (
        '{"intent":"advice","tasks":["t1"],"neededTools":["memory"],'
        '"riskFocus":["sodium"],"responseStyle":"warm"}'
    )


def _tool_plan_json() -> str:
    return (
        '{"planSummary":"need recent events",'
        '"toolCalls":[{"name":"query_recent_food_events","arguments":{"days":3},"reason":"need trend"}]}'
    )


def _tool_answer_json() -> str:
    return (
        '{"answer":"建议下一餐少盐少油。","riskLevel":"medium",'
        '"actionItems":[{"title":"减盐","when":"next_meal","how":"少酱料","priority":"p1"}],'
        '"mealAdvice":[{"meal":"dinner","dos":["蔬菜"],"donts":["油炸"],"alternatives":["清蒸鱼"]}],'
        '"followUp":["明天复盘晚餐选择"],"sources":["tool:query_recent_food_events"]}'
    )


class AgentLLMGatewayTestCase(unittest.TestCase):
    def test_retry_without_response_format_when_unsupported(self):
        calls: list[dict] = []

        def transport(payload):
            calls.append(dict(payload))
            if "response_format" in payload:
                raise LLMGatewayError("LLM call failed: 400 unsupported response_format")
            return {"choices": [{"message": {"content": _planner_json()}}]}

        gateway = AgentLLMGateway(transport=transport)
        out = gateway.planner(scene="chat", user_message="hello", context={}, evidence=[])

        self.assertEqual(out["data"]["intent"], "advice")
        self.assertEqual(len(calls), 2)
        self.assertIn("response_format", calls[0])
        self.assertNotIn("response_format", calls[1])

    def test_parse_json_from_code_fence(self):
        def transport(_payload):
            return {
                "choices": [
                    {
                        "message": {
                            "content": (
                                "Sure, here is the JSON:\n"
                                "```json\n"
                                + _planner_json()
                                + "\n```"
                            )
                        }
                    }
                ]
            }

        gateway = AgentLLMGateway(transport=transport)
        out = gateway.planner(scene="chat", user_message="hello", context={}, evidence=[])
        self.assertEqual(out["data"]["responseStyle"], "warm")

    def test_tool_planner_retry_without_response_format(self):
        calls: list[dict] = []

        def transport(payload):
            calls.append(dict(payload))
            if "response_format" in payload:
                raise LLMGatewayError("LLM call failed: 400 unsupported response_format")
            return {"choices": [{"message": {"content": _tool_plan_json()}}]}

        gateway = AgentLLMGateway(transport=transport)
        out = gateway.tool_planner(
            scene="chat",
            user_message="推荐晚餐",
            context={},
            tool_catalog=[{"name": "query_recent_food_events"}],
        )
        self.assertEqual(out["data"]["toolCalls"][0]["name"], "query_recent_food_events")
        self.assertEqual(len(calls), 2)
        self.assertIn("response_format", calls[0])
        self.assertNotIn("response_format", calls[1])

    def test_tool_answer_parse_from_code_fence(self):
        def transport(_payload):
            return {
                "choices": [
                    {
                        "message": {
                            "content": "```json\n" + _tool_answer_json() + "\n```",
                        }
                    }
                ]
            }

        gateway = AgentLLMGateway(transport=transport)
        out = gateway.tool_answer(scene="chat", user_message="晚餐吃啥", context={}, tool_plan={}, tool_results=[])
        self.assertEqual(out["data"]["riskLevel"], "medium")
        self.assertEqual(out["data"]["actionItems"][0]["priority"], "p1")


if __name__ == "__main__":
    unittest.main()
