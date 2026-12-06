"""Authenticated chatbot API backed by OpenRouter and PostgreSQL history."""
# Nạp thành phần cần dùng: annotations.
from __future__ import annotations

# Nạp thành phần cần dùng: UUID.
from uuid import UUID

# Nạp thành phần cần dùng: APIRouter, Depends, HTTPException.
from fastapi import APIRouter, Depends, HTTPException, status
# Nạp thành phần cần dùng: HTTPAuthorizationCredentials, HTTPBearer.
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
# Nạp thành phần cần dùng: JWTError, jwt.
from jose import JWTError, jwt
# Nạp thành phần cần dùng: BaseModel, ConfigDict, Field.
from pydantic import BaseModel, ConfigDict, Field

# Nạp thành phần cần dùng: config.
from app import config
# Nạp thành phần cần dùng: OpenRouterError, complete_chat.
from app.core.qwen_client import OpenRouterError, complete_chat
# Nạp thành phần cần dùng: repository.
from app.db.repository import repository

# Gán giá trị cho router.
router = APIRouter(tags=["Chatbot"])
# Gán giá trị cho bearer.
bearer = HTTPBearer(auto_error=False)
# Gán giá trị cho SYSTEM_PROMPT.
SYSTEM_PROMPT = (
    "You are the Wildnote biodiversity assistant. Always reply in English, "
    "be concise, and distinguish established facts from uncertainty. Give safe, "
    "non-invasive observation advice. Do not claim to identify an image; direct "
    "the user to the Scan feature for image identification. "
    "Format replies cleanly for a mobile chat screen: use short headings, "
    "concise bullet points (**Label**: value), and avoid wide multi-column tables "
    "(at most 2 short columns if a table is truly helpful)."
)


# Định nghĩa lớp ChatRequest để nhóm dữ liệu và hành vi liên quan.
class ChatRequest(BaseModel):
    # Gán giá trị cho model_config.
    model_config = ConfigDict(populate_by_name=True)
    # Gán giá trị cho message.
    message: str = Field(min_length=1, max_length=8000)
    # Gán giá trị cho conversation_id.
    conversation_id: UUID | None = Field(default=None, alias="conversationId")


# Định nghĩa lớp FeedbackRequest để nhóm dữ liệu và hành vi liên quan.
class FeedbackRequest(BaseModel):
    # Gán giá trị cho rating.
    rating: int = Field(ge=-1, le=1)
    # Gán giá trị cho comment.
    comment: str | None = Field(default=None, max_length=2000)


# Định nghĩa hàm current_user_id và các bước xử lý của hàm.
def current_user_id(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
) -> UUID:
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if credentials is None or credentials.scheme.lower() != "bearer":
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=401, detail="Authentication required")
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not config.JWT_SECRET_KEY:
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=503, detail="Chatbot JWT verification is not configured")
    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Gán giá trị cho payload.
        payload = jwt.decode(
            credentials.credentials,
            config.JWT_SECRET_KEY,
            algorithms=[config.JWT_ALGORITHM],
        )
        # Gán giá trị cho user_id.
        user_id = UUID(str(payload["sub"]))
        token_version = payload.get("ver", 0)
        if isinstance(token_version, bool) or not isinstance(token_version, int):
            raise ValueError("Invalid token version")
    except (JWTError, KeyError, ValueError) as exc:
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=401, detail="Invalid access token") from exc
    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if not repository.user_is_active(user_id, token_version):
            # Báo lỗi để nơi gọi xử lý.
            raise HTTPException(status_code=401, detail="Account is not active")
    except HTTPException:
        # Báo lỗi để nơi gọi xử lý.
        raise
    except Exception as exc:
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=503, detail="Account status is unavailable") from exc
    # Trả kết quả cho nơi gọi hàm.
    return user_id


@router.post("/chat")
async def send_message(body: ChatRequest, user_id: UUID = Depends(current_user_id)):
    # Gán giá trị cho message.
    message = body.message.strip()
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not message:
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=422, detail="Message cannot be empty")
    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Gán giá trị cho (conversation_id, history).
        conversation_id, history = repository.begin_turn(
            user_id, body.conversation_id, message
        )
    except LookupError as exc:
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=404, detail="Conversation was not found") from exc
    except Exception as exc:
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=503, detail="Chat history database is unavailable") from exc
    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Gán giá trị cho (answer, model_name, token_count).
        answer, model_name, token_count = await complete_chat(
            [{"role": "system", "content": SYSTEM_PROMPT}, *history]
        )
    except OpenRouterError as exc:
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=502, detail="The AI provider could not answer") from exc
    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Gán giá trị cho saved.
        saved = repository.save_assistant_message(
            conversation_id, answer, model_name, token_count
        )
    except Exception as exc:
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=503, detail="Could not save the assistant reply") from exc
    # Trả kết quả cho nơi gọi hàm.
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
    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Gán giá trị cho messages.
        messages = repository.get_conversation(user_id, conversation_id)
    except Exception as exc:
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=503, detail="Could not load chat history") from exc
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not messages:
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=404, detail="Conversation was not found")
    # Trả kết quả cho nơi gọi hàm.
    return {"conversationId": str(conversation_id), "messages": messages}


@router.post("/messages/{message_id}/feedback", status_code=status.HTTP_201_CREATED)
def submit_feedback(
    message_id: UUID,
    body: FeedbackRequest,
    user_id: UUID = Depends(current_user_id),
):
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if body.rating not in (-1, 1):
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=422, detail="Rating must be -1 or 1")
    # Thực hiện xử lý và chuẩn bị bắt lỗi nếu thao tác thất bại.
    try:
        # Gán giá trị cho feedback_id.
        feedback_id = repository.save_feedback(
            user_id, message_id, body.rating, body.comment
        )
    except LookupError as exc:
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=404, detail="Assistant message was not found") from exc
    except Exception as exc:
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=503, detail="Could not save feedback") from exc
    # Trả kết quả cho nơi gọi hàm.
    return {"feedbackId": str(feedback_id), "messageId": str(message_id)}
