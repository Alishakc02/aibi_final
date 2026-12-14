import json

import httpx

from aibi.setting import Settings


def ask_json(system: str, question: str) -> dict:
    r = httpx.post("https://api.anthropic.com/v1/messages", timeout=60,
                   headers={"x-api-key": Settings.LLM_API_KEY, "anthropic-version": "2023-06-01"},
                   json={"model": Settings.LLM_MODEL, "max_tokens": 2000, "system": system,
                         "messages": [{"role": "user", "content": question}]})
    r.raise_for_status()
    text = "".join(b.get("text", "") for b in r.json()["content"])
    return json.loads(text[text.find("{"):text.rfind("}") + 1])
