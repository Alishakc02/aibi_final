import json

import httpx

from aibi.setting import Settings


def ask_json(system: str, question: str) -> dict:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{Settings.LLM_MODEL}:generateContent"
    r = httpx.post(url, timeout=60, headers={"x-goog-api-key": Settings.LLM_API_KEY},
                   json={"systemInstruction": {"parts": [{"text": system}]},
                         "contents": [{"role": "user", "parts": [{"text": question}]}],
                         "generationConfig": {"responseMimeType": "application/json"}})
    r.raise_for_status()
    parts = r.json()["candidates"][0]["content"]["parts"]
    return json.loads("".join(p.get("text", "") for p in parts))
