"""Reporting Agent: takes collected figures, writes a narrative, checks it, else falls back."""
import json
import logging
import re

import httpx

from aibi.setting import Settings
from aibi.util import llm

audit = logging.getLogger("aibi.audit")
NUMBER = re.compile(r"\d+(?:,\d{3})*(?:\.\d+)?")


def numbers(text: str) -> set[float]:
    return {round(float(n.replace(",", "")), 2) for n in NUMBER.findall(text)}


def narrative(facts: dict, fallback: str) -> str:
    if not Settings.LLM_API_KEY:
        return fallback
    system = ("Write a 3 to 5 sentence executive summary of these sales figures. Use only numbers "
              "that appear in them, written as digits. Do not calculate new numbers or guess causes. "
              'Reply with JSON only: {"summary": str}.')
    data = json.dumps(facts)
    try:
        text = str(llm.ask_json(system, data)["summary"]).strip()
    except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError):
        audit.info("report narrative: AI call failed, using standard summary")
        return fallback
    if not text or not numbers(text) <= numbers(data):
        audit.info("report narrative: unverified numbers, using standard summary")
        return fallback
    return text
