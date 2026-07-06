"""
Core logic for the Immigration Document Explainer.

This module holds the model name, the prompt, the JSON parsing and the call to
Claude. Both app.py (the web UI) and evaluate.py (the eval harness) import from
here, so the two stay in sync and the UI never runs during evaluation.
"""

import json
import anthropic

# You can switch this to a faster or cheaper model later.
MODEL = "claude-sonnet-4-6"

SYSTEM_PROMPT = """You are an assistant who explains United States immigration \
documents in plain, calm language for people who may be anxious and who may not \
be native English speakers.

Rules:
- Explain only what the document says. Do not add facts, dates, numbers, names, \
examples, dimensions, requirements or procedures that are not in the document.
- Include every date, number, deadline and requirement the document does state. Do \
not drop or skip a fact the document provides.
- Base next_steps only on actions the document itself states or clearly requires. \
Do not invent outside advice, such as how to reschedule, what extra documents to \
gather, or how to mail things, unless the document says so.
- You may add exactly one general reminder to next_steps: that the reader consult a \
licensed immigration attorney or a DOJ-accredited representative for advice about \
their case. Add nothing else beyond the document.
- You do not give legal advice.
- Be accurate about deadlines. If a deadline is unclear, say it is unclear. Never \
guess or estimate a date.
- In the glossary, define each term in general, simple language. Do not attach \
requirements or specifics to a term that the document did not state.
- Use short sentences and simple words.

Return your answer as strict JSON with this exact shape:
{
  "summary": "2 to 4 sentence plain-language summary",
  "deadlines": ["each important date or deadline as a short string"],
  "next_steps": ["each concrete action the person should consider"],
  "glossary": [{"term": "...", "definition": "..."}]
}
Return JSON only. No text before or after the JSON.
"""


def parse_json(raw):
    """Claude sometimes wraps JSON in code fences. Strip them before parsing."""
    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    return json.loads(raw)


def explain(client, document_text, target_language="English"):
    """Send the document to Claude and return the parsed result dict."""
    user_msg = f"Document:\n\n{document_text}"
    if target_language and target_language != "English":
        user_msg += (
            f"\n\nWrite the summary, next_steps and glossary definitions "
            f"in {target_language}."
        )
    msg = client.messages.create(
        model=MODEL,
        max_tokens=1500,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_msg}],
    )
    return parse_json(msg.content[0].text)
