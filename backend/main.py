"""The live checker's server.

POST /api/check    read a pasted answer. No AI is called.
POST /api/ask      ask one AI the same shopping question 3 times and read the answers.
GET  /api/example  three saved answers of the study, read the same way. No AI is called.
GET  /api/status   the limits, and how many questions are left today.
GET  /health       only {"ok": true}, so that a host can see that the server runs.

Nothing a visitor sends is saved or logged, and every text is returned as plain JSON.
"""

import json

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from sifarish import collect, providers
from sifarish import settings as study

from . import ask, reader, settings
from .limits import Limits

PASTE_STILL_WORKS = "You can still paste an AI's answer and check it."
MESSAGES = {
    "day": f"Today's free questions are used up. {PASTE_STILL_WORKS}",
    "limit": f"The AI service's free limit is reached for now. {PASTE_STILL_WORKS}",
    "visitor": f"You have used your {settings.QUESTIONS_PER_VISITOR} questions for today. {PASTE_STILL_WORKS}",
    "busy": f"The AI is busy. Please try again in a minute. {PASTE_STILL_WORKS}",
    "setup": f"Asking a question is not set up on this server. {PASTE_STILL_WORKS}",
    "failed": f"The AI did not answer in time. Please try again. {PASTE_STILL_WORKS}",
}
STATUS_CODES = {"day": 429, "limit": 429, "visitor": 429, "busy": 503, "setup": 503, "failed": 504}


class Pasted(BaseModel):
    text: str


class Question(BaseModel):
    question: str


def problem(status, code, message):
    return JSONResponse({"error": code, "message": message}, status)


def result(given, saved, named, **more):
    readings = [reader.read(a["text"]) for a in given]
    notes = dict.fromkeys(note for r in readings for note in r["notes"])
    return {"answers_read": len(given), "products": reader.facts(readings, saved, named),
            "notes": list(notes), **more}


def study_example(site_dir):
    """The 3 answers of the source without search, for the question behind the page's opening
    tag, in Hinglish. The opening tag is picked by a fixed random number, not by a person."""
    data = json.loads((site_dir / "data.json").read_text(encoding="utf-8"))
    opening = next(c for c in data["claims"] if c["id"] == data["opening"])
    question = next(q for q in data["questions"] if q["id"] == opening["question_id"])
    saved = [a for a in question["answers"] if a["source"] == "gemini" and a["language"] == "hinglish"]
    return question["text"]["hinglish"], sorted(saved, key=lambda a: a["repeat"]), data["sources"]["gemini"]["model"]


def direct_address(request):
    return request.client.host if request.client else "unknown"


def create_app(origins, env=None, send=providers.send, limits=None, site_dir=study.SITE_DIR,
               runs_dir=study.RUNS_DIR, visitor=direct_address):
    """`origins` are the addresses of our own site. Every other caller is refused.
    `visitor` reads the visitor's address from a request."""
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    env = collect.read_env(study.ENV_PATH) if env is None else env
    limits = limits or Limits()
    saved = reader.load_shop_checks(runs_dir)
    named = reader.load_study(site_dir)

    @app.middleware("http")
    async def guard(request: Request, call_next):
        if request.url.path != "/health" and request.headers.get("origin") not in origins:
            return problem(403, "not allowed", "Only the Sifarish website can use this server.")
        if request.method == "POST":
            size = request.headers.get("content-length", "")
            if not size.isdigit() or int(size) > settings.MAX_BODY_BYTES:
                return problem(413, "too long", "This text is too long.")
        try:
            return await call_next(request)
        except Exception:  # never log it: an error text could hold what the visitor wrote
            return problem(500, "failed", "Something went wrong on the server.")

    # Added last, so it is outermost and an error reply can also be read by our page.
    app.add_middleware(CORSMiddleware, allow_origins=list(origins), allow_methods=["GET", "POST"],
                       allow_headers=["Content-Type"])

    @app.exception_handler(RequestValidationError)
    async def not_understood(request, error):
        return problem(422, "not understood", "The server could not read this request.")

    @app.get("/health")
    def health():
        return {"ok": True}

    @app.get("/api/status")
    def status():
        return {
            "max_answer_chars": settings.MAX_ANSWER_CHARS, "max_question_chars": settings.MAX_QUESTION_CHARS,
            "questions_per_visitor": settings.QUESTIONS_PER_VISITOR, "ai": settings.AI_LABEL,
            "can_ask": not collect.missing_keys(settings.AI, env), "left_today": limits.left_today(),
        }

    @app.post("/api/check")
    def check_answer(body: Pasted):
        if not body.text.strip():
            return problem(422, "empty", "Paste an AI's answer first.")
        if len(body.text) > settings.MAX_ANSWER_CHARS:
            return problem(413, "too long", f"Please paste at most {settings.MAX_ANSWER_CHARS:,} characters.")
        return result([{"text": body.text}], saved, named)

    @app.post("/api/ask")
    def ask_question(body: Question, request: Request):
        if len(body.question) > settings.MAX_QUESTION_CHARS:
            return problem(413, "too long", f"Please use at most {settings.MAX_QUESTION_CHARS} characters.")
        if not ask.is_shopping(body.question):
            return problem(422, "not shopping", ask.NOT_SHOPPING)
        if collect.missing_keys(settings.AI, env):
            return problem(STATUS_CODES["setup"], "setup", MESSAGES["setup"])
        address = visitor(request)
        reached = limits.take(address)
        if reached:
            return problem(STATUS_CODES[reached], reached, MESSAGES[reached])
        question = ask.full_question(body.question)
        try:
            answers = ask.ask_all(question, env, send)
        except ask.NoAnswer as none:
            limits.give_back(address)
            return problem(STATUS_CODES[none.code], none.code, MESSAGES[none.code])
        return result(answers, saved, named, question=question, answers=answers, ai=settings.AI_LABEL,
                      asked=settings.ANSWERS_PER_QUESTION, left_today=limits.left_today())

    @app.get("/api/example")
    def example():
        try:
            question, answers, ai = study_example(site_dir)
        except (OSError, ValueError, KeyError, StopIteration):
            return problem(404, "no example", "There is no saved example yet.")
        return result(answers, saved, named, question=question, ai=ai, asked=len(answers),
                      answers=[{"text": a["text"], "cut_off": False} for a in answers],
                      saved_on=answers[0]["time_utc"])

    return app
