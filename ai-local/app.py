"""FastAPI entry point for the local learning assistant."""
from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from core.pipeline import ConversationPipeline
from core import ontology, rules
from core.store import load_jsonl, read_json, write_json

DATA_DIR = Path(__file__).resolve().parent / "data"

app = FastAPI(title="My Local AI")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"]
    ,
    allow_headers=["*"],
)

pipeline = ConversationPipeline()


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)
    allow_web: bool = False


class ChatResponse(BaseModel):
    answer: str
    sources: List[str] = []
    learned: bool = False


class RuleRequest(BaseModel):
    if_text: str
    reply_text: str


class SearchRequest(BaseModel):
    query: str


class MemoryRequest(BaseModel):
    notes: Optional[List[str]] = None
    preferences: Optional[Dict[str, Any]] = None


@app.post("/chat", response_model=ChatResponse)
async def chat_endpoint(payload: ChatRequest) -> ChatResponse:
    result = await pipeline.handle_message(payload.message, allow_web=payload.allow_web)
    return ChatResponse(**result)


@app.post("/rules", response_model=Dict[str, str])
async def create_rule(payload: RuleRequest) -> Dict[str, str]:
    new_rule = rules.add_rule(payload.if_text, payload.reply_text)
    pipeline.reload_rules()
    return {"if_text": new_rule.trigger, "reply_text": new_rule.reply}


@app.get("/rules", response_model=List[Dict[str, str]])
async def list_rules() -> List[Dict[str, str]]:
    return [{"if_text": rule.trigger, "reply_text": rule.reply} for rule in rules.load_rules()]


@app.post("/search", response_model=ChatResponse)
async def search_endpoint(payload: SearchRequest) -> ChatResponse:
    result = await pipeline.handle_message(payload.query, allow_web=True)
    return ChatResponse(**result)


@app.get("/facts", response_model=List[Dict[str, Any]])
async def facts_endpoint(topic: Optional[str] = Query(None)) -> List[Dict[str, Any]]:
    facts = load_jsonl("facts.jsonl")
    if topic:
        topic_lower = topic.lower()
        facts = [f for f in facts if topic_lower in f.get("topic", "").lower()]
    return facts


@app.get("/memory", response_model=Dict[str, Any])
async def get_memory() -> Dict[str, Any]:
    return read_json("memory/profile.json", default={"notes": [], "preferences": {}})


@app.post("/memory", response_model=Dict[str, Any])
async def update_memory(payload: MemoryRequest) -> Dict[str, Any]:
    memory = read_json("memory/profile.json", default={"notes": [], "preferences": {}})
    if payload.notes is not None:
        memory["notes"] = payload.notes
    if payload.preferences is not None:
        memory["preferences"] = payload.preferences
    write_json("memory/profile.json", memory)
    return memory


@app.get("/aliases", response_model=Dict[str, str])
async def get_aliases() -> Dict[str, str]:
    return ontology.load_aliases()


class AliasRequest(BaseModel):
    alias: str
    canonical: str


@app.post("/aliases", response_model=Dict[str, str])
async def set_alias(payload: AliasRequest) -> Dict[str, str]:
    if not payload.alias or not payload.canonical:
        raise HTTPException(status_code=400, detail="Alias et canon requis")
    ontology.save_alias(payload.alias, payload.canonical)
    return ontology.load_aliases()


@app.get("/health")
async def health() -> Dict[str, str]:
    return {"status": "ok"}


__all__ = ["app"]
