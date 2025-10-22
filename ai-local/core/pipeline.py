"""Conversation pipeline orchestrating rules, facts, search and memory."""
from __future__ import annotations

import asyncio
import datetime as dt
from typing import Any, Dict, List, Optional

from . import ontology, rank, rules, summarize
from .search import web_search
from .store import append_jsonl, load_jsonl

FACTS_PATH = "facts.jsonl"
LOG_CONVERSATION = "logs/conversation.jsonl"
LOG_LEARNING = "logs/learning.jsonl"


class ConversationPipeline:
    def __init__(self) -> None:
        self.reload_rules()
        self._ensure_index()

    def reload_rules(self) -> None:
        self.rules = rules.load_rules()

    def _ensure_index(self) -> None:
        facts = load_jsonl(FACTS_PATH)
        documents = [
            {"topic": fact.get("topic", ""), "text": f"{fact.get('topic', '')} {fact.get('summary', '')}"}
            for fact in facts
        ]
        rank.rebuild_index(documents)

    def _log(self, path: str, payload: Dict[str, Any]) -> None:
        record = {"timestamp": dt.datetime.utcnow().isoformat() + "Z", **payload}
        append_jsonl(path, [record])

    def _load_facts(self) -> List[Dict[str, Any]]:
        return load_jsonl(FACTS_PATH)

    async def handle_message(self, message: str, allow_web: bool = False) -> Dict[str, Any]:
        normalized = ontology.normalize_text(message)
        alias_match = ontology.detect_alias(message)
        if alias_match and alias_match.confidence >= 0.9:
            ontology.save_alias(alias_match.alias, alias_match.canonical)
            self._log(LOG_LEARNING, {"type": "alias", "alias": alias_match.alias, "canonical": alias_match.canonical})
            reply = f"Compris: {alias_match.alias} correspond à {alias_match.canonical}."
            return {"answer": reply, "sources": [], "learned": True}

        for rule in self.rules:
            if rule.applies_to(normalized):
                self._log(LOG_CONVERSATION, {"type": "rule", "input": message, "reply": rule.reply})
                return {"answer": rule.reply, "sources": [], "learned": False}

        facts = self._load_facts()
        documents = [
            {"topic": fact.get("topic", ""), "text": f"{fact.get('topic', '')} {fact.get('summary', '')}", "fact": fact}
            for fact in facts
        ]
        ranked = rank.rank(normalized, documents, top_k=1)
        if ranked:
            fact = ranked[0][0]["fact"]
            answer = fact.get("summary", "Je le sais")
            sources = fact.get("sources", [])[:3]
            self._log(LOG_CONVERSATION, {"type": "fact", "input": message, "reply": answer})
            return {"answer": answer + format_sources(sources), "sources": sources, "learned": False}

        if not allow_web:
            response = "Je ne sais pas encore. Veux-tu que je cherche ?"
            self._log(LOG_CONVERSATION, {"type": "unknown", "input": message, "reply": response})
            return {"answer": response, "sources": [], "learned": False}

        pages = await web_search(normalized, limit=5)
        if not pages:
            response = "Je n'ai rien trouvé pour le moment."
            self._log(LOG_CONVERSATION, {"type": "search-empty", "input": message, "reply": response})
            return {"answer": response, "sources": [], "learned": False}

        combined_text = " ".join(page["content"] for page in pages)
        summary = summarize.summarize(combined_text, max_sentences=3)
        summary = summary or "Je n'ai pas pu résumer les résultats."
        sources = [page["url"] for page in pages][:3]
        topic = normalized.lower().strip()
        fact_record = {
            "topic": topic,
            "summary": summary,
            "sources": sources,
            "last_learned": dt.datetime.utcnow().isoformat() + "Z",
        }
        append_jsonl(FACTS_PATH, [fact_record])
        self._ensure_index()
        self._log(LOG_LEARNING, {"type": "fact", "topic": topic, "sources": sources})
        reply = summary + format_sources(sources)
        self._log(LOG_CONVERSATION, {"type": "search", "input": message, "reply": reply})
        return {"answer": reply, "sources": sources, "learned": True}


def format_sources(sources: List[str]) -> str:
    if not sources:
        return ""
    formatted = ", ".join(f"{i+1}. {url}" for i, url in enumerate(sources[:3]))
    return f" Sources: {formatted}."


__all__ = ["ConversationPipeline"]
