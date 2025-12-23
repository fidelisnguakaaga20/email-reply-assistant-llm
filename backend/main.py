from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, ValidationError
from typing import List, Optional, Literal, Dict, Any
import time
import os
from pathlib import Path

from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
from sentence_transformers import SentenceTransformer
import torch

import numpy as np
import faiss


# =========================================================
# STAGE 1 — STRICT JSON CONTRACT (RESPONSE SCHEMA)
# =========================================================

Tone = Literal["neutral", "friendly", "firm"]
KBMode = Literal["off", "on"]


class Citation(BaseModel):
    source: Literal["kb"] = "kb"
    id: str
    snippet: str


class Meta(BaseModel):
    latency_ms: int = 0
    model: str = ""
    kb_used: bool = False


class DraftResponse(BaseModel):
    reply_subject: str
    reply_body: str
    tone: Tone
    language: Literal["en"] = "en"
    needs_human_review: bool = True  # // ALWAYS TRUE (DRAFT ONLY)
    safety_flags: List[str] = Field(default_factory=list)
    citations: List[Citation] = Field(default_factory=list)
    meta: Meta


class DraftRequest(BaseModel):
    from_: Optional[str] = Field(default=None, alias="from")
    to: Optional[str] = None
    subject: str
    body: str
    customer_name: Optional[str] = None
    tone: Optional[Tone] = None
    kb_mode: KBMode = "off"


# =========================================================
# STAGE 4 — RELIABILITY GATE 1: CLASSIFICATION JSON
# =========================================================

class AnalyzeResponse(BaseModel):
    email_type: Literal["billing", "support", "sales", "other"]
    urgency: Literal["low", "med", "high"]
    missing_info: List[str]


def analyze_email(subject: str, body: str) -> AnalyzeResponse:
    text = f"{subject}\n{body}".lower()

    email_type: AnalyzeResponse.__annotations__["email_type"] = "other"
    if any(k in text for k in ["invoice", "billing", "payment", "charge", "refund", "receipt"]):
        email_type = "billing"
    elif any(k in text for k in ["bug", "issue", "error", "problem", "help", "support", "unable", "cannot"]):
        email_type = "support"
    elif any(k in text for k in ["pricing", "quote", "demo", "purchase", "buy", "plan"]):
        email_type = "sales"

    urgency: AnalyzeResponse.__annotations__["urgency"] = "low"
    if any(k in text for k in ["urgent", "asap", "immediately", "right now", "today"]):
        urgency = "high"
    elif any(k in text for k in ["soon", "quick", "fast"]):
        urgency = "med"

    missing: List[str] = []
    if email_type in ["billing", "support"]:
        if ("invoice" in text or "order" in text) and not any(x in text for x in ["order #", "order id", "invoice #", "invoice id"]):
            missing.append("order_id_or_invoice_id")
        if "account" in text and "@" not in text:
            missing.append("account_email")

    return AnalyzeResponse(email_type=email_type, urgency=urgency, missing_info=missing)


# =========================================================
# STAGE 4 — RELIABILITY GATE 0: SAFETY FLAGS
# =========================================================

RISKY_KEYWORDS = [
    "password", "otp", "one-time password", "verification code",
    "send me your login", "credentials", "card number", "cvv",
    "bank account", "seed phrase", "private key",
]


def detect_safety_flags(subject: str, body: str) -> List[str]:
    text = f"{subject}\n{body}".lower()
    flags: List[str] = []
    for kw in RISKY_KEYWORDS:
        if kw in text:
            flags.append(f"risky_request:{kw}")
    return flags


# =========================================================
# FASTAPI APP
# =========================================================

app = FastAPI(
    title="Email Reply Assistant API",
    description="Draft-only email reply assistant with reliability gates + KB RAG + strict JSON response.",
    version="1.0.0",
)

FRONTEND_ORIGIN = os.getenv("FRONTEND_ORIGIN", "http://localhost:3000")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_ORIGIN, "http://127.0.0.1:3000"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =========================================================
# LLM (LOCAL) — Flan-T5 small (your existing choice)
# =========================================================

HF_MODEL_NAME = "google/flan-t5-small"
print(f"Loading HuggingFace model: {HF_MODEL_NAME} ...")
tokenizer = AutoTokenizer.from_pretrained(HF_MODEL_NAME)
model = AutoModelForSeq2SeqLM.from_pretrained(HF_MODEL_NAME)
print("HF model loaded.")


# =========================================================
# STAGE 3 — KNOWLEDGE BASE RAG (LOCAL FILES + FAISS)
# Folder: backend/data/kb/*.md or *.txt
# =========================================================

EMBED_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
print(f"Loading embedding model: {EMBED_MODEL_NAME} ...")
embed_model = SentenceTransformer(EMBED_MODEL_NAME)

BASE_DIR = Path(__file__).parent
KB_DIR = BASE_DIR / "data" / "kb"

class KBChunk(BaseModel):
    id: str
    text: str
    path: str

KB_CHUNKS: List[KBChunk] = []
KB_INDEX: Optional[faiss.IndexFlatIP] = None
KB_EMB: Optional[np.ndarray] = None


def _chunk_text(raw: str, max_chars: int = 900) -> List[str]:
    parts = [p.strip() for p in raw.split("\n\n") if p.strip()]
    chunks: List[str] = []
    buf = ""
    for p in parts:
        if len(buf) + len(p) + 2 <= max_chars:
            buf = (buf + "\n\n" + p).strip()
        else:
            if buf.strip():
                chunks.append(buf.strip())
            buf = p
    if buf.strip():
        chunks.append(buf.strip())
    return chunks


def kb_build() -> None:
    global KB_CHUNKS, KB_INDEX, KB_EMB

    KB_CHUNKS = []
    KB_INDEX = None
    KB_EMB = None

    if not KB_DIR.exists():
        KB_DIR.mkdir(parents=True, exist_ok=True)

    files = []
    files += sorted(KB_DIR.glob("*.md"))
    files += sorted(KB_DIR.glob("*.txt"))

    for fp in files:
        raw = fp.read_text(encoding="utf-8", errors="ignore")
        chunks = _chunk_text(raw)
        for i, ch in enumerate(chunks):
            KB_CHUNKS.append(KBChunk(
                id=f"{fp.stem}-chunk-{i}",
                text=ch,
                path=str(fp),
            ))

    if not KB_CHUNKS:
        print("KB is empty. KB mode will return 0 citations.")
        return

    print(f"KB chunks loaded: {len(KB_CHUNKS)}")

    with torch.no_grad():
        emb = embed_model.encode(
            [c.text for c in KB_CHUNKS],
            convert_to_tensor=False,
            normalize_embeddings=True,
        )

    KB_EMB = np.array(emb, dtype="float32")
    dim = KB_EMB.shape[1]
    KB_INDEX = faiss.IndexFlatIP(dim)
    KB_INDEX.add(KB_EMB)
    print("KB FAISS index ready.")


def kb_retrieve(query: str, top_k: int = 3) -> List[Citation]:
    if KB_INDEX is None or KB_EMB is None or not KB_CHUNKS:
        return []

    with torch.no_grad():
        q = embed_model.encode([query], convert_to_tensor=False, normalize_embeddings=True)

    qv = np.array(q, dtype="float32")
    scores, idxs = KB_INDEX.search(qv, top_k)

    citations: List[Citation] = []
    for i in idxs[0].tolist():
        if i < 0 or i >= len(KB_CHUNKS):
            continue
        chunk = KB_CHUNKS[i]
        snippet = chunk.text[:240].replace("\n", " ").strip()
        citations.append(Citation(source="kb", id=chunk.id, snippet=snippet))

    return citations


# Build KB at startup
kb_build()


# =========================================================
# STAGE 4 — GATES + VALIDATION + FALLBACK
# =========================================================

def safe_fallback(req: DraftRequest, flags: List[str], analysis: AnalyzeResponse) -> DraftResponse:
    tone: Tone = req.tone or "neutral"
    name = req.customer_name or "there"

    if flags:
        body = (
            f"Hi {name},\n\n"
            "Thanks for reaching out. For your security, I can’t assist with requests involving passwords, OTPs, "
            "verification codes, or sensitive account access without proper verification.\n\n"
            "Please contact support through the official channel and include:\n"
            "- Your account email\n"
            "- Any relevant order/invoice ID (if applicable)\n"
            "- A brief description of what you need\n\n"
            "Once verified, we’ll guide you through the correct steps.\n\n"
            "Best regards,\nSupport Team"
        )
        return DraftResponse(
            reply_subject=f"Re: {req.subject}".strip(),
            reply_body=body,
            tone=tone,
            needs_human_review=True,
            safety_flags=flags,
            citations=[],
            meta=Meta(latency_ms=0, model="rule-based-fallback", kb_used=False),
        )

    missing_block = ""
    if analysis.missing_info:
        missing_block = "To help you quickly, could you confirm:\n" + "\n".join(
            [f"- {x.replace('_', ' ')}" for x in analysis.missing_info]
        ) + "\n\n"

    body = (
        f"Hi {name},\n\n"
        "Thanks for your message.\n\n"
        f"{missing_block}"
        "Once I have those details, I’ll be able to assist you right away.\n\n"
        "Best regards,\nSupport Team"
    )

    return DraftResponse(
        reply_subject=f"Re: {req.subject}".strip(),
        reply_body=body,
        tone=tone,
        needs_human_review=True,
        safety_flags=[],
        citations=[],
        meta=Meta(latency_ms=0, model="rule-based-fallback", kb_used=False),
    )


def llm_draft_body(req: DraftRequest, analysis: AnalyzeResponse, citations: List[Citation]) -> str:
    tone: Tone = req.tone or "neutral"

    tone_line = {
        "friendly": "Write a friendly reply.",
        "neutral": "Write a neutral professional reply.",
        "firm": "Write a firm but polite reply.",
    }[tone]

    context_block = ""
    if citations:
        joined = "\n".join([f"- {c.snippet} (ref: {c.id})" for c in citations])
        context_block = (
            "\n\nUse ONLY the following knowledge base context for factual claims:\n"
            f"{joined}\n"
        )

    missing_block = ""
    if analysis.missing_info:
        missing_block = (
            "\n\nIf information is missing, ask clarifying questions. Missing items:\n"
            + "\n".join([f"- {x}" for x in analysis.missing_info])
            + "\n"
        )

    prompt = (
        "You are an email reply assistant. You must produce a DRAFT reply that will be reviewed by a human.\n"
        f"{tone_line}\n"
        "Do NOT invent policy details. If you don't know, ask for the exact info you need.\n"
        "Keep it practical and readable.\n"
        "End with: Best regards,\\nSupport Team\n"
        f"{context_block}"
        f"{missing_block}\n"
        f"Incoming email subject: {req.subject}\n"
        f"Incoming email body: {req.body}\n\n"
        "Draft reply:\n"
    )

    inputs = tokenizer(prompt, return_tensors="pt", truncation=True, max_length=512)
    outputs = model.generate(**inputs, max_new_tokens=220, num_beams=4)
    text = tokenizer.decode(outputs[0], skip_special_tokens=True).strip()

    if not text:
        raise RuntimeError("Empty LLM output")

    return text


def generate_draft(req: DraftRequest) -> DraftResponse:
    t0 = time.time()

    # Gate 1: classification
    analysis = analyze_email(req.subject, req.body)

    # Gate 0: safety
    flags = detect_safety_flags(req.subject, req.body)
    if flags:
        resp = safe_fallback(req, flags, analysis)
        resp.meta.latency_ms = int((time.time() - t0) * 1000)
        return resp

    # Gate 2: RAG (optional by request.kb_mode)
    citations: List[Citation] = []
    kb_used = False
    if req.kb_mode == "on":
        kb_used = True
        citations = kb_retrieve(f"{req.subject}\n{req.body}", top_k=3)

    # Gate 3: LLM draft
    tone: Tone = req.tone or "neutral"

    try:
        reply_body = llm_draft_body(req, analysis, citations)
        model_used = HF_MODEL_NAME
    except Exception:
        resp = safe_fallback(req, [], analysis)
        resp.meta.latency_ms = int((time.time() - t0) * 1000)
        return resp

    candidate: Dict[str, Any] = {
        "reply_subject": f"Re: {req.subject}".strip(),
        "reply_body": reply_body,
        "tone": tone,
        "language": "en",
        "needs_human_review": True,
        "safety_flags": [],
        "citations": [c.model_dump() for c in citations],
        "meta": {"latency_ms": 0, "model": model_used, "kb_used": kb_used},
    }

    # Gate 4: schema validation
    try:
        validated = DraftResponse(**candidate)
    except ValidationError:
        validated = safe_fallback(req, [], analysis)

    validated.meta.latency_ms = int((time.time() - t0) * 1000)
    validated.meta.model = model_used
    validated.meta.kb_used = kb_used
    return validated


# =========================================================
# STAGE 2 — API ENDPOINTS
# =========================================================

@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "service": "email-reply-assistant",
        "model": HF_MODEL_NAME,
        "embed_model": EMBED_MODEL_NAME,
        "kb_chunks": len(KB_CHUNKS),
    }


@app.post("/analyze", response_model=AnalyzeResponse)
def analyze(payload: DraftRequest):
    return analyze_email(payload.subject, payload.body)


@app.post("/draft", response_model=DraftResponse)
def draft(payload: DraftRequest):
    return generate_draft(payload)
