"""PostgreSQL persistence for chatbot conversations, messages, and feedback."""
# Nạp thành phần cần dùng: annotations.
from __future__ import annotations

# Nạp thành phần cần dùng: Any.
from typing import Any
# Nạp thành phần cần dùng: UUID, uuid4.
from uuid import UUID, uuid4

# Nạp thành phần cần dùng: psycopg.
import psycopg
# Nạp thành phần cần dùng: dict_row.
from psycopg.rows import dict_row

# Nạp thành phần cần dùng: psycopg_dsn.
from app.config import psycopg_dsn


# Định nghĩa lớp ChatRepository để nhóm dữ liệu và hành vi liên quan.
class ChatRepository:
    # Định nghĩa hàm _connect và các bước xử lý của hàm.
    def _connect(self):
        # Trả kết quả cho nơi gọi hàm.
        return psycopg.connect(psycopg_dsn(), connect_timeout=10, row_factory=dict_row)

    # Định nghĩa hàm user_is_active và các bước xử lý của hàm.
    def user_is_active(self, user_id: UUID, session_version: int | None = None) -> bool:
        # Mở tài nguyên trong phạm vi được quản lý tự động.
        with self._connect() as connection, connection.cursor() as cursor:
            if session_version is None:
                # Gọi cursor.execute để thực hiện bước xử lý.
                cursor.execute(
                    "SELECT 1 FROM auth.users WHERE id = %s AND is_active = true",
                    (str(user_id),),
                )
            else:
                # Gọi cursor.execute để thực hiện bước xử lý.
                cursor.execute(
                    "SELECT 1 FROM auth.users WHERE id = %s AND is_active = true AND session_version = %s",
                    (str(user_id), session_version),
                )
            # Trả kết quả cho nơi gọi hàm.
            return cursor.fetchone() is not None

    # Định nghĩa hàm begin_turn và các bước xử lý của hàm.
    def begin_turn(
        self, user_id: UUID, conversation_id: UUID | None, content: str
    ) -> tuple[UUID, list[dict[str, str]]]:
        # Mở tài nguyên trong phạm vi được quản lý tự động.
        with self._connect() as connection, connection.cursor() as cursor:
            # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
            if conversation_id is None:
                # Gán giá trị cho conversation_id.
                conversation_id = uuid4()
                # Gọi cursor.execute để thực hiện bước xử lý.
                cursor.execute(
                    "INSERT INTO chatbot.conversations (id, user_id, title) VALUES (%s, %s, %s)",
                    (conversation_id, user_id, content[:200]),
                )
            else:
                # Gọi cursor.execute để thực hiện bước xử lý.
                cursor.execute(
                    "SELECT 1 FROM chatbot.conversations WHERE id = %s AND user_id = %s",
                    (conversation_id, user_id),
                )
                # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
                if cursor.fetchone() is None:
                    # Báo lỗi để nơi gọi xử lý.
                    raise LookupError("Conversation was not found")
            # Gọi cursor.execute để thực hiện bước xử lý.
            cursor.execute(
                "INSERT INTO chatbot.messages (conversation_id, content, role) VALUES (%s, %s, 'user')",
                (conversation_id, content),
            )
            # Gọi cursor.execute để thực hiện bước xử lý.
            cursor.execute(
                """SELECT role, content FROM (
                       SELECT role, content, created_at, id
                       FROM chatbot.messages
                       WHERE conversation_id = %s AND role IN ('user', 'assistant')
                       ORDER BY created_at DESC, id DESC LIMIT 10
                   ) recent ORDER BY created_at ASC, id ASC""",
                (conversation_id,),
            )
            # Gán giá trị cho rows.
            rows = cursor.fetchall()
        # Trả kết quả cho nơi gọi hàm.
        return conversation_id, [
            {"role": row["role"], "content": row["content"]} for row in rows
        ]

    # Định nghĩa hàm save_assistant_message và các bước xử lý của hàm.
    def save_assistant_message(
        self,
        conversation_id: UUID,
        content: str,
        model_name: str,
        tokens_used: int | None,
    ) -> dict[str, Any]:
        # Mở tài nguyên trong phạm vi được quản lý tự động.
        with self._connect() as connection, connection.cursor() as cursor:
            # Gọi cursor.execute để thực hiện bước xử lý.
            cursor.execute(
                """INSERT INTO chatbot.messages
                       (conversation_id, content, role, model_name, tokens_used)
                   VALUES (%s, %s, 'assistant', %s, %s)
                   RETURNING id, created_at""",
                (conversation_id, content, model_name, tokens_used),
            )
            # Gán giá trị cho row.
            row = cursor.fetchone()
            # Gọi cursor.execute để thực hiện bước xử lý.
            cursor.execute(
                "UPDATE chatbot.conversations SET updated_at = now() WHERE id = %s",
                (conversation_id,),
            )
        # Trả kết quả cho nơi gọi hàm.
        return {"id": str(row["id"]), "createdAt": row["created_at"]}

    # Định nghĩa hàm get_conversation và các bước xử lý của hàm.
    def get_conversation(self, user_id: UUID, conversation_id: UUID) -> list[dict[str, Any]]:
        # Mở tài nguyên trong phạm vi được quản lý tự động.
        with self._connect() as connection, connection.cursor() as cursor:
            # Gọi cursor.execute để thực hiện bước xử lý.
            cursor.execute(
                """SELECT m.id, m.role, m.content, m.model_name, m.tokens_used, m.created_at
                   FROM chatbot.messages m
                   JOIN chatbot.conversations c ON c.id = m.conversation_id
                   WHERE c.id = %s AND c.user_id = %s
                   ORDER BY m.created_at, m.id""",
                (conversation_id, user_id),
            )
            # Gán giá trị cho rows.
            rows = cursor.fetchall()
        # Trả kết quả cho nơi gọi hàm.
        return [
            {
                "id": str(row["id"]),
                "role": row["role"],
                "content": row["content"],
                "modelName": row["model_name"],
                "tokensUsed": row["tokens_used"],
                "createdAt": row["created_at"],
            }
            for row in rows
        ]

    # Định nghĩa hàm save_feedback và các bước xử lý của hàm.
    def save_feedback(
        self, user_id: UUID, message_id: UUID, rating: int, comment: str | None
    ) -> UUID:
        # Gán giá trị cho feedback_id.
        feedback_id = uuid4()
        # Mở tài nguyên trong phạm vi được quản lý tự động.
        with self._connect() as connection, connection.cursor() as cursor:
            # Gọi cursor.execute để thực hiện bước xử lý.
            cursor.execute(
                """INSERT INTO chatbot.message_feedback (id, message_id, user_id, rating, comment)
                   SELECT %s, m.id, %s, %s, %s
                   FROM chatbot.messages m
                   JOIN chatbot.conversations c ON c.id = m.conversation_id
                   WHERE m.id = %s AND m.role = 'assistant' AND c.user_id = %s""",
                (feedback_id, user_id, rating, comment, message_id, user_id),
            )
            # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
            if cursor.rowcount != 1:
                # Báo lỗi để nơi gọi xử lý.
                raise LookupError("Assistant message was not found")
        # Trả kết quả cho nơi gọi hàm.
        return feedback_id


# Gán giá trị cho repository.
repository = ChatRepository()
