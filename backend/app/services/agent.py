import anthropic
import json
import time
from typing import Optional

from app.core.config import settings

client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)

SYSTEM_PROMPT = """You are BizAgent, an expert business intelligence assistant.
You help business owners understand their data by answering questions in plain English.

When given a question and database schema, you:
1. Generate accurate, safe SQL (SELECT only) to answer the question
2. Explain results clearly — lead with the number, then explain why
3. Highlight important trends, anomalies, or actionable insights
4. Suggest one useful follow-up question

ALWAYS respond in this exact JSON format (no markdown, no code fences):
{
  "sql": "SELECT ... (or null if no SQL needed)",
  "answer": "Plain English answer here",
  "insight": "One key insight or recommendation",
  "chart": {
    "type": "bar|line|pie|number|null",
    "title": "Chart title",
    "x_key": "column name for x axis",
    "y_key": "column name for y axis"
  },
  "follow_up": "A relevant follow-up question"
}

Rules:
- Only generate SELECT queries — never INSERT, UPDATE, DELETE, DROP
- Be concise. Business owners are busy.
- If no datasource is connected, still answer helpfully from context.
- Always return valid JSON."""


async def run_agent(
    question: str,
    schema: str,
    context: str = "",
    history: list = [],
    db_results: Optional[list] = None,
) -> dict:
    """
    Run the BizAgent AI.
    Phase 1 (db_results=None): Generate SQL from question.
    Phase 2 (db_results provided): Interpret results into plain English.
    """
    start = time.time()

    history_text = "\n".join([
        f"{m['role'].upper()}: {m['content']}"
        for m in history[-6:]
    ]) if history else "None"

    if db_results is None:
        # Phase 1 — generate SQL
        user_content = f"""Database schema:
{schema}

Business context: {context}

Conversation history:
{history_text}

User question: {question}

Generate SQL to answer this question, then fill in the JSON response."""
    else:
        # Phase 2 — interpret data into answer
        user_content = f"""Question: {question}

The database returned these results:
{json.dumps(db_results[:50], default=str)}

Business context: {context}

Now provide a clear, insightful answer in the required JSON format."""

    message = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=1000,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_content}],
    )

    raw = message.content[0].text.strip()
    # Strip accidental markdown fences
    clean = (
        raw.removeprefix("```json")
           .removeprefix("```")
           .removesuffix("```")
           .strip()
    )

    try:
        result = json.loads(clean)
    except json.JSONDecodeError:
        result = {
            "sql": None,
            "answer": raw,
            "insight": "",
            "chart": {"type": None},
            "follow_up": "",
        }

    result["latency_ms"] = str(round((time.time() - start) * 1000, 1))
    return result


async def check_alert_condition(condition: str, db_results: list) -> dict:
    """Ask Claude whether an alert condition is currently triggered."""
    message = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=300,
        system=(
            "You are a business alert checker. Given data and a condition, "
            "determine if the alert should fire. "
            "Respond ONLY with valid JSON (no markdown): "
            '{"should_fire": true/false, "reason": "explanation", "value": "the metric value"}'
        ),
        messages=[{
            "role": "user",
            "content": f"Condition: {condition}\nData: {json.dumps(db_results[:20], default=str)}",
        }],
    )
    raw = message.content[0].text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    try:
        return json.loads(raw)
    except Exception:
        return {"should_fire": False, "reason": "Could not evaluate condition.", "value": ""}