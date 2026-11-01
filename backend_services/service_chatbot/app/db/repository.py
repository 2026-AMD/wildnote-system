"""PostgreSQL persistence for chatbot conversations, messages, and feedback."""
from __future__ import annotations

from typing import Any
from uuid import UUID, uuid4

import psycopg
from psycopg.rows import dict_row

from app.config import psycopg_dsn


class ChatRepository:
    def _connect(self):
        return psycopg.connect(psycopg_dsn(), connect_timeout=10, row_factory=dict_row)

    def user_is_active(self, user_id: UUID) -> bool:
        with self._connect() as connection, connection.cursor() as cursor:
            cursor.execute(
                "SELECT 1 FROM auth.users WHERE id = %s AND is_active = true",
                (str(user_id),),
            )
            return cursor.fetchone() is not None

    def begin_turn(
        self, user_id: UUID, conversation_id: UUID | None, content: str
    ) -> tuple[UUID, list[dict[str, str]]]:
        with self._connect() as connection, connection.cursor() as cursor:
            if conversation_id is None:
                conversation_id = uuid4()
                cursor.execute(
                    "INSERT INTO chatbot.conversations (id, user_id, title) VALUES (%s, %s, %s)",
                    (conversation_id, user_id, content[:200]),
                )
            else:
                cursor.execute(
                    "SELECT 1 FROM chatbot.conversations WHERE id = %s AND user_id = %s",
                    (conversation_id, user_id),
                )
                if cursor.fetchone() is None:
                    raise LookupError("Conversation was not found")
            cursor.execute(
                "INSERT INTO chatbot.messages (conversation_id, content, role) VALUES (%s, %s, 'user')",
                (conversation_id, content),
            )
            cursor.execute(
                """SELECT role, content FROM (
                       SELECT role, content, created_at, id
                       FROM chatbot.messages
                       WHERE conversation_id = %s AND role IN ('user', 'assistant')
                       ORDER BY created_at DESC, id DESC LIMIT 10
                   ) recent ORDER BY created_at ASC, id ASC""",
                (conversation_id,),
            )
            rows = cursor.fetchall()
        return conversation_id, [
            {"role": row["role"], "content": row["content"]} for row in rows
        ]

    def save_assistant_message(
        self,
        conversation_id: UUID,
        content: str,
        model_name: str,
        tokens_used: int | None,
    ) -> dict[str, Any]:
        with self._connect() as connection, connection.cursor() as cursor:
            cursor.execute(
                """INSERT INTO chatbot.messages
                       (conversation_id, content, role, model_name, tokens_used)
                   VALUES (%s, %s, 'assistant', %s, %s)
                   RETURNING id, created_at""",
                (conversation_id, content, model_name, tokens_used),
            )
            row = cursor.fetchone()
            cursor.execute(
                "UPDATE chatbot.conversations SET updated_at = now() WHERE id = %s",
                (conversation_id,),
            )
        return {"id": str(row["id"]), "createdAt": row["created_at"]}

    def get_conversation(self, user_id: UUID, conversation_id: UUID) -> list[dict[str, Any]]:
        with self._connect() as connection, connection.cursor() as cursor:
            cursor.execute(
                """SELECT m.id, m.role, m.content, m.model_name, m.tokens_used, m.created_at
                   FROM chatbot.messages m
                   JOIN chatbot.conversations c ON c.id = m.conversation_id
                   WHERE c.id = %s AND c.user_id = %s
                   ORDER BY m.created_at, m.id""",
                (conversation_id, user_id),
            )
            rows = cursor.fetchall()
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

    def save_feedback(
        self, user_id: UUID, message_id: UUID, rating: int, comment: str | None
    ) -> UUID:
        feedback_id = uuid4()
        with self._connect() as connection, connection.cursor() as cursor:
            cursor.execute(
                """INSERT INTO chatbot.message_feedback (id, message_id, user_id, rating, comment)
                   SELECT %s, m.id, %s, %s, %s
                   FROM chatbot.messages m
                   JOIN chatbot.conversations c ON c.id = m.conversation_id
                   WHERE m.id = %s AND m.role = 'assistant' AND c.user_id = %s""",
                (feedback_id, user_id, rating, comment, message_id, user_id),
            )
            if cursor.rowcount != 1:
                raise LookupError("Assistant message was not found")
        return feedback_id


repository = ChatRepository()
