import unittest

from services.agent_schema import (
    SchemaValidationError,
    validate_analyst_output,
    validate_coach_output,
    validate_memory_update_output,
    validate_planner_output,
    validate_reviewer_output,
)


class AgentSchemaValidationTestCase(unittest.TestCase):
    def test_planner_valid(self):
        data = {
            "intent": "meal_advice",
            "tasks": ["read weekly trend", "assess sodium risk"],
            "neededTools": ["memory", "rag"],
            "riskFocus": ["sodium"],
            "responseStyle": "concise",
        }
        out = validate_planner_output(data)
        self.assertEqual(out["intent"], "meal_advice")

    def test_planner_invalid_missing_key(self):
        with self.assertRaises(SchemaValidationError):
            validate_planner_output({"intent": "x"})

    def test_analyst_valid(self):
        data = {
            "riskLevel": "medium",
            "findings": [{"issue": "high sodium", "evidence": "3 high sodium meals", "severity": "high"}],
            "evidenceSources": ["aha-sodium-limit"],
            "contraindications": ["allergen: peanut"],
            "personalizationNotes": "user tends to order takeout in the evening",
        }
        out = validate_analyst_output(data)
        self.assertEqual(out["riskLevel"], "medium")

    def test_coach_valid(self):
        data = {
            "summary": "Reduce sodium tonight and increase fiber tomorrow.",
            "riskLevel": "medium",
            "actionItems": [
                {"title": "Swap soup base", "when": "dinner", "how": "choose clear soup", "priority": "p1"}
            ],
            "mealAdvice": [
                {"meal": "dinner", "dos": ["more vegetables"], "donts": ["processed meat"], "alternatives": ["steamed fish"]}
            ],
            "followUp": ["Record next meal sodium estimate"],
        }
        out = validate_coach_output(data)
        self.assertEqual(out["riskLevel"], "medium")

    def test_reviewer_invalid_enum(self):
        with self.assertRaises(SchemaValidationError):
            validate_reviewer_output(
                {
                    "approved": True,
                    "finalAnswer": "ok",
                    "finalRiskLevel": "critical",
                    "safetyChecks": ["x"],
                    "evidenceSources": ["y"],
                }
            )

    def test_memory_update_valid(self):
        data = {
            "memoryUpdates": [
                {
                    "memoryKey": "goal_focus",
                    "memoryValue": "长期关注减脂",
                    "confidence": 0.82,
                    "reason": "用户连续多次询问减脂建议",
                }
            ]
        }
        out = validate_memory_update_output(data)
        self.assertEqual(len(out["memoryUpdates"]), 1)

    def test_memory_update_invalid_confidence(self):
        with self.assertRaises(SchemaValidationError):
            validate_memory_update_output(
                {
                    "memoryUpdates": [
                        {
                            "memoryKey": "goal_focus",
                            "memoryValue": "x",
                            "confidence": 1.5,
                            "reason": "y",
                        }
                    ]
                }
            )


if __name__ == "__main__":
    unittest.main()
