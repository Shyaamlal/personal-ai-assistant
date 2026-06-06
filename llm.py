"""
Thin LLM client — one place that talks to the model.

Uses an OpenAI-compatible endpoint, so the same code works against Groq,
OpenAI, or any compatible provider just by changing LLM_BASE_URL in .env.
The key never appears in code — it's read from the environment.
"""

import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

_BASE_URL = os.environ.get("LLM_BASE_URL", "https://api.groq.com/openai/v1")
_API_KEY = os.environ.get("LLM_API_KEY")
_MODEL = os.environ.get("LLM_MODEL", "openai/gpt-oss-120b")

_client = None


def _get_client() -> OpenAI:
    """Build the client on first use, with a clear message if the key is missing.

    (Constructing it lazily — rather than at import — means a missing key gives
    a readable error instead of a stack trace the moment the file is imported.)
    """
    global _client
    if not _API_KEY:
        raise SystemExit("LLM_API_KEY missing from .env — can't reach the model.")
    if _client is None:
        _client = OpenAI(base_url=_BASE_URL, api_key=_API_KEY)
    return _client


def chat(system: str, user: str, temperature: float = 0.2) -> str:
    """One round-trip: a system instruction + a user message in, text out.

    Low temperature by default — for grounded, repeatable answers over notes
    we want the model steady, not creative.
    """
    resp = _get_client().chat.completions.create(
        model=_MODEL,
        temperature=temperature,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    )
    return resp.choices[0].message.content.strip()
