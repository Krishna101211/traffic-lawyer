import sys
import os
import re
import random
from typing import Optional
from contextlib import asynccontextmanager

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel

from lawyer_friend.config import config
from lawyer_friend.utils import logger

try:
    from lawyer_friend.agent import aget_answer
except Exception:
    aget_answer = None

try:
    from lawyer_friend.auth import (
        _create_user,
        _verify_user,
        _user_exists,
        _get_full_name,
        _get_user,
        _check_admin,
    )
except Exception:
    _create_user = None
    _verify_user = None
    _user_exists = None
    _get_full_name = None
    _get_user = None
    _check_admin = None

try:
    from lawyer_friend.memory import get_session, save_session
except Exception:
    get_session = None
    save_session = None

try:
    from lawyer_friend.utils import validate_input, sanitize_input
except Exception:
    validate_input = None
    sanitize_input = None

try:
    from lawyer_friend.ingest import ingest_data, is_data_ingested
except Exception as e:
    logger.warning(f"Ingest module not available: {e}")
    ingest_data = None
    is_data_ingested = None

STATIC_DIR = os.path.join(
    os.path.dirname(__file__), "frontend", "s2c", "screenshot-to-code-main", "dist"
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting Lawyer Friend API...")

    if ingest_data is not None and is_data_ingested is not None:
        if not is_data_ingested():
            logger.info("No data found in vector DB, starting ingestion...")
            try:
                result = ingest_data()
                logger.info(f"Ingestion complete: {result}")
            except Exception as e:
                logger.error(f"Ingestion failed: {e}")
        else:
            logger.info("Vector DB already has data, skipping ingestion")

    yield

    logger.info("Shutting down Lawyer Friend API...")


app = FastAPI(title="Lawyer Friend API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

GUEST_FREE_QUESTIONS = 3
LOGGED_IN_FREE_QUESTIONS = 3

guest_question_counts = {}

GREETING_PATTERNS = re.compile(
    r"^(hi|hello|hey|howdy|greetings|good\s*(morning|afternoon|evening|night)|"
    r"what'?s\s*up|sup|yo|hola|namaste|namaskar)\b",
    re.IGNORECASE,
)

IDENTITY_PATTERNS = re.compile(
    r"(who\s+are\s+you|what\s+are\s+you|what'?s\s+your\s+name|"
    r"tell\s+me\s+about\s+yourself|introduce\s+yourself|"
    r"what\s+can\s+you\s+do|what\s+do\s+you\s+do|"
    r"are\s+you\s+a+(bot|ai|robot|assistant|lawyer|attorney))",
    re.IGNORECASE,
)

THANK_PATTERNS = re.compile(
    r"^(thanks|thank\s+you|thx|ty|appreciate\s+it|thanks\s+a\s+lot|"
    r"thank\s+you\s+so\s+much|many\s+thanks)\b",
    re.IGNORECASE,
)

BYE_PATTERNS = re.compile(
    r"^(bye|goodbye|see\s*you|later|take\s*care|good\s*night|"
    r"have\s*a\s*good\s*day|cheers|cya|ttyl)\b",
    re.IGNORECASE,
)

INSTANT_GREETING_RESPONSES = [
    "Namaste! Main hoon **Lawyer Friend** — aapka apna legal assistant for Maharashtra traffic rules. Kya madad chahiye aaj?",
    "Hello! **Lawyer Friend** yahan hai aapki seva mein. Traffic rules, fines, licenses — kuch bhi poochein!",
    "Swagat hai! Main **Lawyer Friend** hoon. Bataiye, kya jaanna chahte hain traffic laws ke baare mein?",
    "Hello ji! **Lawyer Friend** at your service. Fines, rules, emergency procedures — sab kuch poochein!",
]

INSTANT_IDENTITY_RESPONSE = (
    "Main hoon **Lawyer Friend** — aapka apna legal assistant jo **Maharashtra Traffic Rules aur Motor Vehicle Laws** mein specialize karta hai.\n\n"
    "**Main aapki kya madad kar sakta hoon:**\n\n"
    " **Traffic Rules** — Koi bhi traffic rule samjhein simple language mein\n\n"
    " **Fines & Penalties** — Har violation ki exact penalty jaanein\n\n"
    " **Accident Guide** — Step-by-step emergency guidance\n\n"
    " **Violation Check** — Apni situation batao, legal analysis paayein\n\n"
    " **License & RC** — DL, RC, permits — sab ki guidance\n\n"
    " **Aapke Rights** — Traffic police ke saamne aapke rights kya hain\n\n"
    " **Police Misconduct** — Agar officer galat behavior kare toh kya karein\n\n"
    " **Complaints** — Wrong challan challenge karna ya shikayat karna\n\n"
    "Bas poocheye — main jawab doonga!"
)

INSTANT_THANK_RESPONSES = [
    "Aapka swagat hai! Koi bhi aur sawaal ho toh zaroor poochein.",
    "Khushi hui madad karke! Zaroor aur kuch poochna ho toh batayein.",
    "Glad I could help! Yaad rakhein, traffic rules ke baare mein hamesha pooch sakte hain.",
]

INSTANT_BYE_RESPONSES = [
    "Alvida! Safe driving karein aur rules follow karein. Lawyer Friend hamesha yahan hai aapke liye!",
    "Dhanyavaad! Yaad rakhein — safety first. Phir milte hain!",
    "Bye! Safe journey ho aapki. Jab bhi zaroorat ho, Lawyer Friend ko yaad karein!",
]


def get_instant_response(prompt: str) -> Optional[str]:
    q = prompt.strip()
    if GREETING_PATTERNS.match(q):
        return random.choice(INSTANT_GREETING_RESPONSES)
    if IDENTITY_PATTERNS.search(q):
        return INSTANT_IDENTITY_RESPONSE
    if THANK_PATTERNS.match(q):
        return random.choice(INSTANT_THANK_RESPONSES)
    if BYE_PATTERNS.match(q):
        return random.choice(INSTANT_BYE_RESPONSES)
    return None


class SignupRequest(BaseModel):
    username: str
    password: str
    full_name: str
    phone_number: str = ""
    linkedin_profile: str = ""


class LoginRequest(BaseModel):
    username: str
    password: str


class ChatRequest(BaseModel):
    question: str
    session_id: str
    username: str = "guest"


@app.post("/api/auth/signup")
async def signup(req: SignupRequest):
    if _create_user is None or _user_exists is None:
        raise HTTPException(status_code=503, detail="Auth service unavailable")

    if _user_exists(req.username):
        raise HTTPException(status_code=409, detail="Username already exists")

    try:
        _create_user(
            req.username,
            req.password,
            req.full_name,
            phone_number=req.phone_number,
            linkedin_profile=req.linkedin_profile,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create user: {e}")

    return {"success": True, "username": req.username}


@app.post("/api/auth/login")
async def login(req: LoginRequest):
    if _verify_user is None or _get_full_name is None or _user_exists is None:
        raise HTTPException(status_code=503, detail="Auth service unavailable")

    if not _user_exists(req.username):
        return {"success": False, "error": "Invalid credentials"}

    if not _verify_user(req.username, req.password):
        return {"success": False, "error": "Invalid credentials"}

    full_name = _get_full_name(req.username)
    is_admin = _check_admin(req.username) if _check_admin is not None else False
    return {
        "success": True,
        "username": req.username,
        "full_name": full_name,
        "is_admin": is_admin,
    }


@app.post("/api/chat")
async def chat(req: ChatRequest):
    if validate_input is not None:
        is_valid, error_msg = validate_input(req.question)
        if not is_valid:
            return {"error": error_msg}

    if sanitize_input is not None:
        req.question = sanitize_input(req.question)

    is_admin = False
    if _check_admin is not None and req.username != "guest":
        is_admin = _check_admin(req.username)

    if not is_admin:
        key = req.session_id
        count = guest_question_counts.get(key, 0)
        if req.username == "guest":
            if count >= GUEST_FREE_QUESTIONS:
                return {
                    "limit_reached": True,
                    "error": "Free limit reached. Please login to ask more questions.",
                    "questions_asked": count,
                    "max_questions": GUEST_FREE_QUESTIONS,
                    "requires_login": True,
                }
        else:
            if count >= LOGGED_IN_FREE_QUESTIONS:
                return {
                    "limit_reached": True,
                    "error": "Daily question limit reached. Please try again tomorrow.",
                    "questions_asked": count,
                    "max_questions": LOGGED_IN_FREE_QUESTIONS,
                }

    instant = get_instant_response(req.question)
    if instant:
        if not is_admin:
            key = req.session_id
            guest_question_counts[key] = guest_question_counts.get(key, 0) + 1
        return {
            "instant": True,
            "answer": instant,
            "token_usage": {
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "total_tokens": 0,
            },
        }

    if aget_answer is None:
        return {"error": "Agent service unavailable"}

    try:
        answer, token_usage = await aget_answer(req.question, req.session_id)
        if not is_admin:
            key = req.session_id
            guest_question_counts[key] = guest_question_counts.get(key, 0) + 1
        remaining = None
        if not is_admin:
            key = req.session_id
            asked = guest_question_counts.get(key, 0)
            if req.username == "guest":
                remaining = GUEST_FREE_QUESTIONS - asked
            else:
                remaining = LOGGED_IN_FREE_QUESTIONS - asked
        return {
            "instant": False,
            "answer": answer,
            "token_usage": token_usage,
            "question_type": "general",
            "questions_remaining": remaining,
            "is_admin": is_admin,
        }
    except Exception as e:
        return {"error": str(e)}


@app.get("/api/session/{session_id}")
async def session(session_id: str):
    if get_session is None:
        raise HTTPException(status_code=503, detail="Memory service unavailable")

    try:
        sess = get_session(session_id)
        return {
            "messages": [
                {
                    "role": m.role,
                    "content": m.content,
                    "question_type": m.question_type,
                }
                for m in sess.messages
            ],
            "profile": {
                "language": sess.profile.language,
                "user_type": sess.profile.user_type,
                "location": sess.profile.location,
            },
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/config")
async def get_config():
    return {
        "languages": config.supported_languages,
        "user_types": config.user_types,
        "max_questions": config.security.max_questions_per_session,
        "max_tokens": config.security.max_tokens_per_session,
    }


@app.get("/api/health")
async def health():
    return {"status": "ok", "vector_db": config.vector_db.provider}


if os.path.isdir(STATIC_DIR):
    app.mount(
        "/assets",
        StaticFiles(directory=os.path.join(STATIC_DIR, "assets")),
        name="assets",
    )

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        file_path = os.path.join(STATIC_DIR, full_path)
        if os.path.isfile(file_path):
            return FileResponse(file_path)
        return FileResponse(os.path.join(STATIC_DIR, "index.html"))
