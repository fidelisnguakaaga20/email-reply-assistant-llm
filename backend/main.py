from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Optional, Literal, Tuple

from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
from sentence_transformers import SentenceTransformer, util
import torch

# ---------------------------------------------------------
# Pydantic models
# ---------------------------------------------------------

class EmailContext(BaseModel):
    subject: str = Field(..., example="Issue with my recent invoice")
    body: str = Field(
        ...,
        example="Hi, I noticed that my last invoice has an incorrect amount..."
    )


class EmailReplyRequest(BaseModel):
    subject: str = Field(..., example="Question about my subscription plan")
    body: str = Field(
        ...,
        example="Hi Nguakaaga, I wanted to ask about the differences between your basic and pro plans..."
    )
    tone: Literal["neutral", "friendly", "formal"] = Field(
        "friendly",
        description="Desired tone of the reply"
    )
    thread_history: Optional[List[EmailContext]] = Field(
        default=None,
        description="Previous emails in this thread for better context"
    )


class EmailReplyResponse(BaseModel):
    reply: str
    matched_context: Optional[str] = None


# ---------------------------------------------------------
# FastAPI app
# ---------------------------------------------------------

app = FastAPI(
    title="Email Reply Assistant API",
    description="Suggests email replies using a local LLM + mini-RAG.",
    version="0.3.0",
)

# Dev CORS: allow all (you can restrict later if you want)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------
# Load LLM (Flan-T5 small)
# ---------------------------------------------------------

HF_MODEL_NAME = "google/flan-t5-small"
print(f"Loading HuggingFace model: {HF_MODEL_NAME} ...")
tokenizer = AutoTokenizer.from_pretrained(HF_MODEL_NAME)
model = AutoModelForSeq2SeqLM.from_pretrained(HF_MODEL_NAME)
print("HF model loaded.")

# ---------------------------------------------------------
# Load embedding model + seed past emails (mini-RAG)
# ---------------------------------------------------------

EMBED_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
print(f"Loading embedding model: {EMBED_MODEL_NAME} ...")
embed_model = SentenceTransformer(EMBED_MODEL_NAME)

# Hard-coded past emails = your "memory" for now
PAST_EMAILS: List[EmailContext] = [
    EmailContext(
        subject="Issue with invoice amount",
        body=(
            "Hi, I think I was overcharged on my last invoice. "
            "The amount is higher than what we agreed for the basic plan."
        ),
    ),
    EmailContext(
        subject="Upgrade to pro plan",
        body=(
            "Hello, I'm interested in upgrading from the basic plan to the pro plan. "
            "Can you explain what additional features I get and how billing will change?"
        ),
    ),
    EmailContext(
        subject="Cancel subscription",
        body=(
            "Hi, I would like to cancel my current subscription at the end of this billing cycle. "
            "Please confirm the steps and any remaining charges."
        ),
    ),
    EmailContext(
        subject="Account access problem",
        body=(
            "Hi, I'm unable to log in to my account even after resetting my password. "
            "Can you help me regain access?"
        ),
    ),
]

print("Computing embeddings for past emails...")
with torch.no_grad():
    PAST_EMB = embed_model.encode(
        [ctx.body for ctx in PAST_EMAILS],
        convert_to_tensor=True,
        normalize_embeddings=True,
    )
print("Past email embeddings ready.")


def retrieve_similar_email(body: str) -> Tuple[Optional[EmailContext], Optional[float]]:
    """
    Mini-RAG:
    - embed current email body
    - find most similar past email by cosine similarity
    - return best match if similarity is high enough
    """
    text = body.strip()
    if not text:
        return None, None

    with torch.no_grad():
        query_emb = embed_model.encode(
            [text],
            convert_to_tensor=True,
            normalize_embeddings=True,
        )

    scores = util.cos_sim(query_emb, PAST_EMB)[0]  # shape: (num_past,)
    best_score, best_idx = torch.max(scores, dim=0)
    score_val = best_score.item()

    # only use context if similarity is reasonably high
    if score_val < 0.45:
        return None, score_val

    return PAST_EMAILS[int(best_idx)], score_val


def _build_reply_template(request: EmailReplyRequest) -> str:
    """Fallback deterministic reply if LLM fails."""
    greeting = "Hi,"
    if request.tone == "friendly":
        greeting = "Hi there,"
    elif request.tone == "formal":
        greeting = "Hello,"

    summary_line = f'Thanks for reaching out about "{request.subject}".'

    has_history = bool(request.thread_history)

    body_lines: List[str] = []
    body_lines.append(greeting)
    body_lines.append("")
    body_lines.append(summary_line)
    body_lines.append("")
    body_lines.append("I’ve read through your message and I understand your concern.")

    if has_history:
        body_lines.append(
            "I’ve also reviewed the previous messages in this thread to get full context."
        )

    body_lines.append("")
    body_lines.append(
        "Here’s what I can do next to help you:\n"
        "- Review the details you mentioned.\n"
        "- Clarify any missing information.\n"
        "- Provide you with the best possible next steps or solution."
    )

    body_lines.append("")
    body_lines.append(
        "If you could share any additional details that you feel are important, "
        "please let me know so I can address everything properly."
    )

    closing = "Best regards,"
    if request.tone == "friendly":
        closing = "Warm regards,"
    elif request.tone == "formal":
        closing = "Kind regards,"

    body_lines.append("")
    body_lines.append(closing)
    body_lines.append("Nguakaaga Mvendaga")

    return "\n".join(body_lines)


def build_reply_llm(request: EmailReplyRequest) -> Tuple[str, Optional[str]]:
    """
    Use Flan-T5 + mini-RAG:
    - retrieve similar past email (if any)
    - include it in prompt as extra context
    - return reply and short description of matched context
    """
    matched, score = retrieve_similar_email(request.body)

    history_block = ""
    matched_desc = None

    if matched is not None and score is not None:
        history_block += (
            "\n\nSimilar past email from another customer:\n"
            f"Subject: {matched.subject}\n"
            f"Body: {matched.body}\n"
        )
        matched_desc = f"{matched.subject} (similarity: {score:.2f})"

    if request.thread_history:
        joined = "\n\n".join(
            [f"Subject: {ctx.subject}\nBody: {ctx.body}" for ctx in request.thread_history]
        )
        history_block += (
            "\n\nEarlier messages in this thread:\n"
            f"{joined}\n"
        )

    prompt = (
        f"You are a helpful email support assistant.\n"
        f"Write a {request.tone} reply to the customer.\n"
        f"Use the similar past email (if provided) and the current message.\n"
        f"Be polite, practical, and concise.\n"
        f"Sign off as 'Nguakaaga Mvendaga'.\n\n"
        f"Current email subject: {request.subject}\n"
        f"Current email body: {request.body}\n"
        f"{history_block}\n"
        f"Reply:\n"
    )

    try:
        inputs = tokenizer(prompt, return_tensors="pt", truncation=True, max_length=512)
        outputs = model.generate(
            **inputs,
            max_new_tokens=256,
            num_beams=4,
        )
        text = tokenizer.decode(outputs[0], skip_special_tokens=True)
        return text.strip(), matched_desc
    except Exception as e:
        print("LLM generation failed, falling back to template:", e)
        return _build_reply_template(request), matched_desc


# ---------------------------------------------------------
# Routes
# ---------------------------------------------------------

@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "service": "email-reply-assistant",
        "model": HF_MODEL_NAME,
        "embed_model": EMBED_MODEL_NAME,
        "memory_size": len(PAST_EMAILS),
    }


@app.post("/suggest-reply", response_model=EmailReplyResponse)
def suggest_reply(payload: EmailReplyRequest):
    reply_text, matched_desc = build_reply_llm(payload)
    return EmailReplyResponse(reply=reply_text, matched_context=matched_desc)
