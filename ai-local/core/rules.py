"""Personal rule management."""
from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional

from .store import load_jsonl, append_jsonl, overwrite_jsonl

RULES_PATH = "rules.jsonl"


@dataclass
class Rule:
    trigger: str
    reply: str

    def applies_to(self, text: str) -> bool:
        return self.trigger.lower() in text.lower()


def load_rules() -> List[Rule]:
    rules_data = load_jsonl(RULES_PATH)
    return [Rule(trigger=r.get("if_text", ""), reply=r.get("reply_text", "")) for r in rules_data if r.get("if_text")]


def add_rule(trigger: str, reply: str) -> Rule:
    trigger = trigger.strip()
    reply = reply.strip()
    record = {"if_text": trigger, "reply_text": reply}
    append_jsonl(RULES_PATH, [record])
    return Rule(trigger=trigger, reply=reply)


def remove_rule(trigger: str) -> None:
    trigger = trigger.strip()
    rules = load_jsonl(RULES_PATH)
    filtered = [r for r in rules if r.get("if_text") != trigger]
    overwrite_jsonl(RULES_PATH, filtered)


__all__ = ["Rule", "load_rules", "add_rule", "remove_rule"]
