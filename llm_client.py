"""
Thin wrapper around the Claude API.

If ANTHROPIC_API_KEY is set, every agent call goes to a real model.
If not, MOCK_MODE kicks in and each agent uses a deterministic, rule-based
stand-in so the *pipeline* is fully runnable and demonstrable without
credentials. Every mock function mirrors exactly what the real prompt
would ask the model to do.
"""
import json
import config

_client = None
if not config.MOCK_MODE:
    import anthropic
    _client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)


def call_llm(system_prompt: str, user_prompt: str) -> str:
    """Generic call used by agents that need free-text reasoning."""
    if config.MOCK_MODE:
        return _mock_reasoning_response(system_prompt, user_prompt)

    response = _client.messages.create(
        model=config.MODEL_NAME,
        max_tokens=config.MAX_TOKENS,
        system=system_prompt,
        messages=[{"role": "user", "content": user_prompt}],
    )
    return response.content[0].text


def call_llm_json(system_prompt: str, user_prompt: str, mock_fallback: dict) -> dict:
    """Used when we need structured JSON back (extraction, classification)."""
    if config.MOCK_MODE:
        return mock_fallback

    full_system = system_prompt + "\n\nRespond ONLY with valid JSON. No markdown, no preamble."
    response = _client.messages.create(
        model=config.MODEL_NAME,
        max_tokens=config.MAX_TOKENS,
        system=full_system,
        messages=[{"role": "user", "content": user_prompt}],
    )
    text = response.content[0].text.strip()
    text = text.replace("```json", "").replace("```", "").strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return mock_fallback  # graceful degrade if model doesn't return clean JSON


def _mock_reasoning_response(system_prompt: str, user_prompt: str) -> str:
    """Very simple placeholder text generator for MOCK_MODE free-text calls."""
    return (
        "[MOCK MODE — no ANTHROPIC_API_KEY set] "
        "This is where Claude's reasoning would appear, grounded in the "
        "provided context. Set ANTHROPIC_API_KEY to see real model output."
    )
