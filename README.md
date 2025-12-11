📧 Email Reply Assistant (Local LLM · FastAPI · Next.js)

A fully local AI tool that generates professional email replies using HuggingFace Transformers, sentence-transformer embeddings, and a FastAPI backend — no paid APIs required.

This project is one of the portfolio projects in my LLM Engineering Roadmap, demonstrating skills in:

Python LLM pipelines

Embedding similarity

FastAPI backend

Next.js frontend

Local model inference

RAG-style memory for past emails

🎥 Project Demos
Loom Demo (Full Walkthrough)

🔗 https://www.loom.com/share/1f3929fb37784f8380d606ad99d09b6c

YouTube Demo (Unlisted)

🔗 https://youtu.be/JeUxBp2Aers

Both videos show the backend, frontend, model loading, and full workflow end-to-end.

🚀 What This App Does

Paste any customer email → select tone → get a clean AI-generated reply trained on local models only.

The system uses:

1️⃣ Local LLM (google/flan-t5-small)

Used for core reply generation — runs entirely offline after downloading once.

2️⃣ Embedding Search (all-MiniLM-L6-v2)

The app stores example “past emails” and retrieves the most similar one to improve reply quality.

3️⃣ Full-Stack Integration

Backend: FastAPI (Python)

Frontend: Next.js (TypeScript)

Communication: REST /suggest-reply

No OpenAI API. No paid services. Everything runs locally on your laptop.

🧠 How It Works (Architecture)
User Input → Next.js Form → FastAPI Backend
           → Embeddings model (MiniLM) finds similar past email
           → Local LLM (Flan-T5) generates improved reply
           → Response returned to front-end for display


This demonstrates a lightweight RAG-style pipeline without external APIs.

🛠️ Tech Stack
Backend (Python + FastAPI)

FastAPI

transformers

sentence-transformers

torch

uvicorn

Frontend (Next.js + TypeScript)

React

Tailwind/Default CSS

Axios

📦 Installation & Running Locally
1. Clone the Repository
git clone https://github.com/fidelisnguakaaga20/email-reply-assistant-llm
cd email-reply-assistant

🖥️ Backend Setup (Python / FastAPI)
cd backend
python -m venv .venv
source .venv/Scripts/activate
pip install -r requirements.txt
uvicorn main:app --reload


Backend runs on:
👉 http://127.0.0.1:8000

👉 Docs: http://127.0.0.1:8000/docs

💻 Frontend Setup (Next.js)
cd frontend
npm install
npm run dev


Frontend runs on:
👉 http://localhost:3000

⭐ Features

✔ Generate email replies using a local HuggingFace model
✔ Embedding search for finding similar past emails
✔ Adjustable tone (friendly, formal, concise)
✔ FastAPI + Next.js full-stack architecture
✔ Zero external APIs — fully offline
✔ Recruiter-ready demo video included

📁 Project Structure
email-reply-assistant/
│
├── backend/
│   ├── main.py
│   ├── requirements.txt
│   └── ...
│
└── frontend/
    ├── pages/
    ├── components/
    ├── package.json
    └── ...

🎯 Why This Project Matters

Recruiters want to see hands-on LLM engineering, not tutorials.

This project demonstrates:

Model loading + inference

Embeddings + vector similarity

Backend API design

Frontend integration

Local-first AI deployment