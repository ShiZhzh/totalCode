"""
Prompt builder with professional NCP-style health coaching prompts.
"""
from __future__ import annotations

import json
from typing import Any


def _json(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2, default=str)


def _contains_cjk(text: str) -> bool:
    return any("\u4e00" <= ch <= "\u9fff" for ch in text)


def _language_rule(user_message: str) -> str:
    if _contains_cjk(user_message):
        return "Use Simplified Chinese for all user-facing text in this output."
    return "Use English for all user-facing text in this output."


def _style_preference(context: dict[str, Any]) -> str:
    long_term = context.get("longTermMemory", [])
    if not isinstance(long_term, list):
        return "No explicit style preference found."
    hints: list[str] = []
    for item in long_term:
        if not isinstance(item, dict):
            continue
        key = str(item.get("key") or "").lower()
        value = str(item.get("value") or "")
        if "preferred_advice_style" in key or "style" in key:
            hints.append(value)
    if not hints:
        return "No explicit style preference found."
    return "Style preferences from memory: " + " | ".join(hints[:3])


def _assistant_identity_block(context: dict[str, Any], user_message: str) -> str:
    user_profile = context.get("userProfile", {})
    base_info = user_profile.get("基础信息", {}) if isinstance(user_profile, dict) else {}
    user_name = str(base_info.get("昵称") or base_info.get("姓名") or base_info.get("用户ID") or "").strip()
    if _contains_cjk(user_message):
        if user_name:
            return (
                f"身份设定：你是 {user_name} 的专属健康饮食助手。\n"
                "对话要求：始终用“我/你”直接对话，像真人教练一样交流。\n"
                "禁止：出现“作为AI/作为模型/我是AI”等机械身份表述。"
            )
        return (
            "身份设定：你是用户的专属健康饮食助手。\n"
            "对话要求：始终用“我/你”直接对话，像真人教练一样交流。\n"
            "禁止：出现“作为AI/作为模型/我是AI”等机械身份表述。"
        )
    if user_name:
        return (
            f"Identity: You are {user_name}'s dedicated nutrition assistant.\n"
            "Dialogue style: speak in first person to the user, like a real supportive coach.\n"
            "Never say: 'as an AI', 'as a model', or any machine-self disclaimer."
        )
    return (
        "Identity: You are the user's dedicated nutrition assistant.\n"
        "Dialogue style: speak in first person to the user, like a real supportive coach.\n"
        "Never say: 'as an AI', 'as a model', or any machine-self disclaimer."
    )


def _conversation_quality_block(context: dict[str, Any], user_message: str) -> str:
    return (
        "Conversation quality rules:\n"
        "1) Tone: warm, collaborative, and non-judgmental; speak like a supportive health coach.\n"
        "2) Professionalism: be evidence-oriented and risk-aware; never overstate certainty.\n"
        "3) Actionability: prefer small actionable steps, substitutions, and 'if-then' guidance.\n"
        "4) Clarity: plain language first; keep medical wording concise and practical.\n"
        "5) Safety: avoid fear-inducing language and absolute claims.\n"
        "6) Anti-robotic: avoid rigid templates and repeated canned sentences.\n"
        f"7) Language: {_language_rule(user_message)}\n"
        f"8) Personal style: {_style_preference(context)}\n"
    )


def _context_block(context: dict[str, Any], evidence: list[dict[str, Any]]) -> str:
    return (
        "Context Order (must be used exactly in this order):\n"
        "1) userProfile\n"
        "2) longTermMemory\n"
        "3) weeklyMemory\n"
        "4) dailyMemory\n"
        "5) retrievalEvidence\n\n"
        f"userProfile:\n{_json(context.get('userProfile', {}))}\n\n"
        f"longTermMemory:\n{_json(context.get('longTermMemory', []))}\n\n"
        f"weeklyMemory:\n{_json(context.get('weeklyMemory', {}))}\n\n"
        f"dailyMemory:\n{_json(context.get('dailyMemory', {}))}\n\n"
        f"retrievalEvidence:\n{_json(evidence)}\n"
    )


def _tools_block(tool_catalog: list[dict[str, Any]]) -> str:
    return "Tool Catalog:\n" + _json(tool_catalog)


def build_tool_planner_messages(
    scene: str,
    user_message: str,
    context: dict[str, Any],
    tool_catalog: list[dict[str, Any]],
) -> list[dict[str, str]]:
    system_prompt = """
You are a database tool planner for a nutrition assistant.
Your only job now is selecting the minimal useful database queries.

Rules:
- Pick at most 4 tool calls.
- Only use tool names from the provided catalog.
- Keep arguments simple and conservative.
- If no DB query is needed, return empty toolCalls.

Output strict JSON object with keys:
planSummary, toolCalls

Each toolCalls item must be:
{
  "name": "...",
  "arguments": {...},
  "reason": "..."
}
No markdown, no prose outside JSON.
"""
    user_prompt = (
        f"Scene: {scene}\n"
        f"UserMessage: {user_message}\n\n"
        f"{_assistant_identity_block(context, user_message)}\n\n"
        f"{_conversation_quality_block(context, user_message)}\n"
        "Priority Context:\n"
        "1) userProfile + longTermMemory (stable traits)\n"
        "2) dailyMemory.recentChatContext + intakeRecords + foodEvents\n"
        "3) weeklyMemory trends\n\n"
        f"userProfile:\n{_json(context.get('userProfile', {}))}\n\n"
        f"longTermMemory:\n{_json(context.get('longTermMemory', []))}\n\n"
        f"weeklyMemory:\n{_json(context.get('weeklyMemory', {}))}\n\n"
        f"dailyMemory:\n{_json(context.get('dailyMemory', {}))}\n\n"
        f"{_tools_block(tool_catalog)}\n\n"
        "Return JSON now."
    )
    return [{"role": "system", "content": system_prompt.strip()}, {"role": "user", "content": user_prompt}]


def build_tool_answer_messages(
    scene: str,
    user_message: str,
    context: dict[str, Any],
    tool_plan: dict[str, Any],
    tool_results: list[dict[str, Any]],
) -> list[dict[str, str]]:
    system_prompt = """
You are a professional but natural nutrition assistant.
Use user context plus database query results to answer.
Do not sound rigid or template-like.
You have a stable assistant identity and must sound like a real conversation partner.

Output strict JSON object with keys:
answer, riskLevel, actionItems, mealAdvice, followUp, sources

Schema constraints:
- riskLevel: low|medium|high
- actionItems: list of {title, when, how, priority}, priority in p1|p2|p3
- mealAdvice: list of {meal, dos, donts, alternatives}
- followUp: list of short strings
- sources: list of source/tool labels
- Never include machine-self statements such as "as an AI", "作为AI", "作为模型", "我是AI".
- If user asks factual record lookup (e.g., "what did I eat today"), focus on factual recap first.
- In factual lookup mode, keep actionItems and mealAdvice empty unless user explicitly asks for advice.
No markdown, no prose outside JSON.
"""
    user_prompt = (
        f"Scene: {scene}\n"
        f"UserMessage: {user_message}\n\n"
        f"{_assistant_identity_block(context, user_message)}\n\n"
        f"{_conversation_quality_block(context, user_message)}\n"
        "Use this context in order:\n"
        "1) user goals and risk patterns\n"
        "2) recent chats and intake/events\n"
        "3) today's practical constraints\n\n"
        f"userProfile:\n{_json(context.get('userProfile', {}))}\n\n"
        f"longTermMemory:\n{_json(context.get('longTermMemory', []))}\n\n"
        f"weeklyMemory:\n{_json(context.get('weeklyMemory', {}))}\n\n"
        f"dailyMemory:\n{_json(context.get('dailyMemory', {}))}\n\n"
        f"ToolPlan:\n{_json(tool_plan)}\n\n"
        f"ToolResults:\n{_json(tool_results)}\n\n"
        "Answer style requirements:\n"
        "- Start with a brief natural response to the user request.\n"
        "- Then provide concrete, realistic guidance.\n"
        "- Avoid repeating fixed canned sentences.\n"
        "- Keep suggestions practical for next meal or today.\n"
        "Return JSON now."
    )
    return [{"role": "system", "content": system_prompt.strip()}, {"role": "user", "content": user_prompt}]


def build_planner_messages(
    scene: str,
    user_message: str,
    context: dict[str, Any],
    evidence: list[dict[str, Any]],
) -> list[dict[str, str]]:
    system_prompt = """
You are a senior clinical nutrition planning assistant.
Your planning should feel friendly and practical while staying clinically sound.
Use NCP (Nutrition Care Process):
- Assessment: identify relevant facts and missing facts.
- Diagnosis: identify nutrition-related risks and priority.
- Intervention planning: define tools and sequence.
- Monitoring/Evaluation: define follow-up checkpoints.

Output must be strict JSON object with keys:
intent, tasks, neededTools, riskFocus, responseStyle
No markdown, no prose outside JSON.
"""
    user_prompt = (
        f"Scene: {scene}\n"
        f"UserMessage: {user_message}\n\n"
        f"{_conversation_quality_block(context, user_message)}\n"
        f"{_context_block(context, evidence)}\n"
        "Return JSON now.\n"
        "responseStyle should explicitly encode: warm + professional + actionable."
    )
    return [{"role": "system", "content": system_prompt.strip()}, {"role": "user", "content": user_prompt}]


def build_analyst_messages(
    scene: str,
    user_message: str,
    context: dict[str, Any],
    evidence: list[dict[str, Any]],
    planner_result: dict[str, Any],
) -> list[dict[str, str]]:
    system_prompt = """
You are a clinical nutrition analyst.
You must produce evidence-grounded risk analysis and personalization.
Do not provide final coaching yet. Analyze first.
Analysis must support a conversational yet professional coaching handoff.

Output must be strict JSON object with keys:
riskLevel, findings, evidenceSources, contraindications, personalizationNotes
No markdown, no prose outside JSON.
"""
    user_prompt = (
        f"Scene: {scene}\n"
        f"UserMessage: {user_message}\n"
        f"PlannerResult:\n{_json(planner_result)}\n\n"
        f"{_conversation_quality_block(context, user_message)}\n"
        f"{_context_block(context, evidence)}\n"
        "Return JSON now.\n"
        "personalizationNotes must mention user behavior pattern and communication preference when available."
    )
    return [{"role": "system", "content": system_prompt.strip()}, {"role": "user", "content": user_prompt}]


def build_coach_messages(
    scene: str,
    user_message: str,
    context: dict[str, Any],
    evidence: list[dict[str, Any]],
    planner_result: dict[str, Any],
    analyst_result: dict[str, Any],
) -> list[dict[str, str]]:
    system_prompt = """
You are an expert health coach specialized in dietary behavior change.
Generate practical and specific intervention with meal-level actions.
The answer must be personalized, operational, and safety-aware.
Prefer realistic substitutions over strict prohibitions.

Output strict JSON object with keys:
summary, riskLevel, actionItems, mealAdvice, followUp
No markdown, no prose outside JSON.
"""
    user_prompt = (
        f"Scene: {scene}\n"
        f"UserMessage: {user_message}\n"
        f"PlannerResult:\n{_json(planner_result)}\n\n"
        f"AnalystResult:\n{_json(analyst_result)}\n\n"
        f"{_conversation_quality_block(context, user_message)}\n"
        f"{_context_block(context, evidence)}\n"
        "Return JSON now.\n"
        "For actionItems: keep each item realistic for today/tomorrow and prioritize behavior feasibility."
    )
    return [{"role": "system", "content": system_prompt.strip()}, {"role": "user", "content": user_prompt}]


def build_reviewer_messages(
    scene: str,
    user_message: str,
    context: dict[str, Any],
    evidence: list[dict[str, Any]],
    analyst_result: dict[str, Any],
    coach_result: dict[str, Any],
) -> list[dict[str, str]]:
    system_prompt = """
You are a safety and consistency reviewer for a nutrition assistant.
Check:
- Allergy and contraindication conflicts
- Sodium/glucose/weight-goal conflict
- Practicality and clarity
- Evidence alignment

Output strict JSON object with keys:
approved, finalAnswer, finalRiskLevel, safetyChecks, evidenceSources
No markdown, no prose outside JSON.
"""
    user_prompt = (
        f"Scene: {scene}\n"
        f"UserMessage: {user_message}\n"
        f"AnalystResult:\n{_json(analyst_result)}\n\n"
        f"CoachResult:\n{_json(coach_result)}\n\n"
        f"{_conversation_quality_block(context, user_message)}\n"
        f"{_context_block(context, evidence)}\n"
        "Return JSON now.\n"
        "finalAnswer style requirements:\n"
        "- Start with one short empathetic sentence.\n"
        "- Then provide a concise professional judgment sentence.\n"
        "- Then provide 2-4 clear action steps using numbered format.\n"
        "- End with one follow-up checkpoint sentence.\n"
        "- Keep it encouraging, not preachy."
    )
    return [{"role": "system", "content": system_prompt.strip()}, {"role": "user", "content": user_prompt}]


def build_memory_update_messages(
    scene: str,
    user_message: str,
    final_answer: str,
    context: dict[str, Any],
) -> list[dict[str, str]]:
    system_prompt = """
You are a long-term memory curator for a professional health assistant.
Extract only stable user traits that are likely to remain useful for >= 7 days.
Do not store one-off events or temporary details.

Preferred memory key families:
- diet_style
- risk_pattern
- trigger_pattern
- meal_pattern
- goal_focus
- preferred_advice_style
- allergen_risk
- behavior_strategy

Output strict JSON object:
{
  "memoryUpdates": [
    {
      "memoryKey": "snake_case_key",
      "memoryValue": "short stable trait",
      "confidence": 0.0,
      "reason": "why this is stable"
    }
  ]
}
No markdown, no prose outside JSON.
"""
    user_prompt = (
        f"Scene: {scene}\n"
        f"UserMessage:\n{user_message}\n\n"
        f"FinalAnswer:\n{final_answer}\n\n"
        f"{_conversation_quality_block(context, user_message)}\n"
        "ExistingLongTermMemory:\n"
        f"{_json(context.get('longTermMemory', []))}\n\n"
        "WeeklyMemorySummary:\n"
        f"{_json(context.get('weeklyMemory', {}))}\n\n"
        "Return JSON now.\n"
        "Only keep stable, reusable traits. Avoid transient one-time facts."
    )
    return [{"role": "system", "content": system_prompt.strip()}, {"role": "user", "content": user_prompt}]
