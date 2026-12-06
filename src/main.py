from contextlib import asynccontextmanager
from typing import Optional, Literal
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles

from src import database
from src.detector import analyze_message
from src.models import (
    MessageRequest,
    ReportRequest,
    SettingRequest,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    database.init_db()
    yield


app = FastAPI(
    title="SpoofShield API",
    description=(
        "Spam text and text spoofing analysis. "
        "Developed by Team Betty for CS 487."
    ),
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "SpoofShield",
        "version": "1.0.0",
    }


@app.post("/api/analyze", status_code=201)
def analyze(request: MessageRequest):
    if not request.sender.strip():
        raise HTTPException(
            status_code=400,
            detail="Sender cannot be empty."
        )

    try:
        result = analyze_message(
            request.sender,
            request.message,
            database.get_spam_senders(),
        )
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    settings = database.get_settings()
    filtering = settings.get(
        "filtering", "standard"
    )

    # Apply user filtering preferences.
    # Preserve the original risk assessment.
    if filtering == "off":
        result["folder"] = "inbox"
        result["flagged"] = False

    elif filtering == "known_only":
        if (
            "known_spam_sender"
            not in result["indicators"]
        ):
            result["folder"] = "inbox"
            result["flagged"] = False

    message_id = database.save_message(result)

    saved_message = database.get_message(
        message_id
    )

    saved_message["show_notification"] = (
        settings.get("notifications") == "true"
        and saved_message["flagged"]
    )

    return saved_message


@app.get("/api/messages")
def list_messages(
    folder: Optional[
        Literal["inbox", "spam"]
    ] = None
):
    return database.get_messages(folder)


@app.get("/api/messages/{message_id}")
def message_details(message_id: int):
    message = database.get_message(message_id)

    if message is None:
        raise HTTPException(
            status_code=404,
            detail="Message not found."
        )

    return message


@app.post(
    "/api/messages/{message_id}/report",
    status_code=201
)
def report(message_id: int, request: ReportRequest):
    report_id = database.report_message(
        message_id,
        request.reason,
    )

    if report_id is None:
        raise HTTPException(
            status_code=404,
            detail="Message not found."
        )

    return {
        "report_id": report_id,
        "status": "pending",
        "message": "Report submitted for review.",
    }


@app.post("/api/messages/{message_id}/unflag")
def unflag(message_id: int):
    message = database.get_message(message_id)

    if message is None:
        raise HTTPException(
            status_code=404,
            detail="Message not found."
        )

    if not database.unflag_message(message_id):
        raise HTTPException(
            status_code=409,
            detail="Message is not flagged."
        )

    return {
        "message": "Message restored to inbox.",
        "data": database.get_message(message_id),
    }


@app.get("/api/reports")
def reports():
    return database.get_reports()


@app.get("/api/settings")
def settings():
    return database.get_settings()


@app.put("/api/settings/{key}")
def update_settings(
    key: str,
    request: SettingRequest
):
    try:
        database.update_setting(
            key,
            request.value
        )
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    return {
        "message": "Setting updated successfully.",
        "settings": database.get_settings(),
    }


@app.get("/api/statistics")
def statistics():
    messages = database.get_messages()

    return {
        "total": len(messages),
        "high": sum(
            m["risk_level"] == "HIGH"
            for m in messages
        ),
        "medium": sum(
            m["risk_level"] == "MEDIUM"
            for m in messages
        ),
        "low": sum(
            m["risk_level"] == "LOW"
            for m in messages
        ),
        "spam": sum(
            m["folder"] == "spam"
            for m in messages
        ),
        "inbox": sum(
            m["folder"] == "inbox"
            for m in messages
        ),
        "reports": len(database.get_reports()),
    }


# Serve the frontend from the same application.
FRONTEND_PATH = (
    Path(__file__).resolve().parent.parent
    / "frontend"
)

app.mount(
    "/",
    StaticFiles(
        directory=str(FRONTEND_PATH),
        html=True
    ),
    name="frontend",
)
