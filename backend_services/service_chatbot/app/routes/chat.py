"""Authenticated chatbot API backed by OpenRouter and PostgreSQL history."""
from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from pydantic import BaseModel, ConfigDict, Field

from app import config
from app.core.qwen_client import OpenRouterError, complete_chat
from app.db.repository import repository

router = APIRouter(tags=["Chatbot"])
bearer = HTTPBearer(auto_error=False)
SYSTEM_PROMPT = (
    "You are the Wildnote biodiversity assistant. Reply in the user's language, "
    "be concise, and distinguish established facts from uncertainty. Give safe, "
    "non-invasive observation advice. Do not claim to identify an image; direct "
    "the user to the Scan feature for image identification."
)


class ChatRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    message: str = Field(min_length=1, max_length=8000)
    conversation_id: UUID | None = Field(default=None, alias="conversationId")


class FeedbackRequest(BaseModel):
    rating: int = Field(ge=-1, le=1)
    comment: str | None = Field(default=None, max_length=2000)


def current_user_id(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
) -> UUID:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="Authentication required")
    if not config.JWT_SECRET_KEY:
        raise HTTPException(status_code=503, detail="Chatbot JWT verification is not configured")
    try:
        payload = jwt.decode(
            credentials.credentials,
            config.JWT_SECRET_KEY,
            algorithms=[config.JWT_ALGORITHM],
        )
        user_id = UUID(str(payload["sub"]))
    except (JWTError, KeyError, ValueError) as exc:
        raise HTTPException(status_code=401, detail="Invalid access token") from exc
    try:
        if not repository.user_is_active(user_id):
            raise HTTPException(status_code=401, detail="Account is not active")
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Account status is unavailable") from exc
    return user_id


@router.post("/chat")
async def send_message(body: ChatRequest, user_id: UUID = Depends(current_user_id)):
    message = body.message.strip()
    if not message:
        raise HTTPException(status_code=422, detail="Message cannot be empty")
    try:
        conversation_id, history = repository.begin_turn(
            user_id, body.conversation_id, message
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="Conversation was not found") from exc
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Chat history database is unavailable") from exc
    try:
        answer, model_name, token_count = await complete_chat(
            [{"role": "system", "content": SYSTEM_PROMPT}, *history]
        )
    except OpenRouterError as exc:
        raise HTTPException(status_code=502, detail="The AI provider could not answer") from exc
    try:
        saved = repository.save_assistant_message(
            conversation_id, answer, model_name, token_count
        )
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Could not save the assistant reply") from exc
    return {
        "conversationId": str(conversation_id),
        "message": {
            **saved,
            "role": "assistant",
            "content": answer,
            "modelName": model_name,
            "tokensUsed": token_count,
        },
    }


@router.get("/conversations/{conversation_id}")
def get_conversation(conversation_id: UUID, user_id: UUID = Depends(current_user_id)):
    try:
        messages = repository.get_conversation(user_id, conversation_id)
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Could not load chat history") from exc
    if not messages:
        raise HTTPException(status_code=404, detail="Conversation was not found")
    return {"conversationId": str(conversation_id), "messages": messages}


@router.post("/messages/{message_id}/feedback", status_code=status.HTTP_201_CREATED)
def submit_feedback(
    message_id: UUID,
    body: FeedbackRequest,
    user_id: UUID = Depends(current_user_id),
):
    if body.rating not in (-1, 1):
        raise HTTPException(status_code=422, detail="Rating must be -1 or 1")
    try:
        feedback_id = repository.save_feedback(
            user_id, message_id, body.rating, body.comment
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="Assistant message was not found") from exc
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Could not save feedback") from exc
    return {"feedbackId": str(feedback_id), "messageId": str(message_id)}
