# 📧 Email Reply Assistant (Draft Only) — Local LLM + RAG + Reliability Gates

A **local-run, production-style Email Reply Assistant** that generates a **safe, editable draft reply** from an incoming email (subject + body).  
It optionally uses **RAG over a local knowledge base** (policies/FAQ/SOP) and **always returns strict, validated JSON** (never auto-sends).

✅ Runs on your laptop  
✅ No paid hosting required  
✅ Safety + validation gates  
✅ Examples + tests included

---

## 🎥 Demo Videos

- ** code: https://github.com/fidelisnguakaaga20/email-reply-assistant-llm

- **Loom (Full Walkthrough):** https://www.loom.com/share/71132b23d4f448349eaa9f91ef52524a?from_recorder=1&focus_title=1  
- **YouTube (Unlisted):** https://youtu.be/f-vXtWoVBO8

What the demos show:
- Local backend + frontend running end-to-end
- Strict JSON output + human review enforced
- KB/RAG grounding with citations
- Missing-info behavior (asks clarifying questions)
- Risky requests flagged + safe refusal language

---

## 🚀 What This App Does

Paste any email → choose tone → toggle KB mode (RAG) → get a **draft reply** you can copy and edit.

**Key behaviors**
- **Draft-only**: `needs_human_review` is always `true`
- **Strict JSON contract**: UI consumes validated JSON only
- **No invented policy**: factual claims must come from KB citations when KB mode is on
- **Safety-first**: risky content triggers safety flags and safe fallback behavior
- **Reliable fallbacks**: if model output fails validation → safe template response

---

## 🧠 Architecture (Reliability-First)

**Flow**
1. **User input** (Next.js UI)
2. **POST /draft** (FastAPI)
3. **Classification gate**  
   - type: billing/support/sales/other  
   - urgency: low/med/high  
   - missing required info list
4. **RAG (optional)**  
   - chunk KB docs → embed → FAISS search → top-k context
5. **Draft generation gate** (LLM)  
   - model asked to output strict JSON only
6. **Schema validation gate** (Pydantic)  
   - if invalid → safe fallback draft (still strict JSON)
7. **UI rendering**  
   - reply subject + reply body  
   - safety flags  
   - citations (collapsible)

---

## ✅ Strict JSON Output (Contract)

Every `/draft` call returns this schema:

```json
{
  "reply_subject": "string",
  "reply_body": "string",
  "tone": "neutral|friendly|firm",
  "language": "en",
  "needs_human_review": true,
  "safety_flags": ["string"],
  "citations": [{"source":"kb","id":"doc-1","snippet":"..."}],
  "meta": {"latency_ms": 0, "model": "..." }
}
Rules:

needs_human_review is always true

risky content must add safety_flags

if details are missing, the draft must request the missing information clearly

KB facts must be grounded via citations (when kb_mode=on)

🛠️ Tech Stack
Backend (Python + FastAPI)

FastAPI

Pydantic

transformers (local LLM)

sentence-transformers (embeddings)

FAISS (local vector index)

Frontend (Next.js Pages Router + TypeScript)

Next.js

React

fetch() to call backend API

📦 Local Setup
1) Clone
bash
Copy code
git clone https://github.com/fidelisnguakaaga20/email-reply-assistant-llm
cd email-reply-assistant-llm
2) Backend (FastAPI)
bash
Copy code
cd backend
pip install -r requirements.txt
python -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
Backend:

Health: http://127.0.0.1:8000/health

Docs: http://127.0.0.1:8000/docs

3) Frontend (Next.js)
bash
Copy code
cd ../frontend
npm install
npm run dev
Frontend:

http://localhost:3000

📚 Knowledge Base (RAG)
KB files live here:

bash
Copy code
backend/data/kb/
  refund_policy.md
  pricing_notes.md
  support_sop.txt
When kb_mode=on:

KB docs are chunked + embedded

FAISS retrieves top matches

drafts include citations (snippet evidence)

the assistant is instructed to use ONLY retrieved KB context for factual claims

When kb_mode=off:

no KB retrieval

citations list is empty

🧪 Tests / Reliability Proof
Run checks (backend must be running for these HTTP checks):

bash
Copy code
cd backend
python tests/run_checks.py
What gets validated:

/health returns OK

valid email returns schema-valid draft

missing-info email triggers clarifying questions

risky email triggers safety flags + safe refusal-style response

📁 Project Structure
pgsql
Copy code
email-reply-assistant-llm/
  backend/
    main.py
    requirements.txt
    data/
      kb/
        refund_policy.md
        pricing_notes.md
        support_sop.txt
    examples/
      valid/
        input.json
        output.json
      risky/
        input.json
        output.json
      missing-info/
        input.json
        output.json
    tests/
      run_checks.py

  frontend/
    pages/
      index.tsx
      _app.tsx
      _document.tsx
    styles/
      globals.css
⭐ Why This Project Matters
This isn’t a prompt demo — it’s a reliability-first LLM system:

strict output contracts (JSON)

validation gates + fallbacks

RAG grounding with citations

safety-aware refusals

tests + example outputs

fully local-run workflow

👤 Author
Nguakaaga Mvendaga
LLM Engineer — RAG · Agents · Tool Calling · Local LLMs · FastAPI

