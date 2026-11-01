# Wildnote Chatbot Service

FastAPI service for the mobile and web clients. It verifies the auth service's
JWT, keeps conversation messages and feedback in the PostgreSQL `chatbot`
schema, and sends model requests to OpenRouter from the backend.

## Setup

1. Apply the PostgreSQL baseline in `infrastructure/postgres/sql`.
2. Copy `.env.example` to `.env`, use the same PostgreSQL password and
   `JWT_SECRET_KEY` as `service_auth`, and add an OpenRouter API key.
3. Install `requirements.txt` in the service environment.
4. Start with `uvicorn app.main:app --reload --host 0.0.0.0 --port 8005`.
5. Set `EXPO_PUBLIC_CHATBOT_API_URL=http://<LAN-IP>:8005` in the frontend.

## API

- `POST /chat` — authenticated `{message, conversationId?}`; creates or
  continues a conversation and stores both user and assistant messages.
- `GET /conversations/{conversationId}` — authenticated message history.
- `POST /messages/{messageId}/feedback` — authenticated `{rating: -1|1,
  comment?}` feedback for an assistant reply.
- `GET /health` — service health.

The API key is read only by this service. The client sends its Wildnote access
token and must never send an OpenRouter key. Remove any old
`EXPO_PUBLIC_OPENROUTER_API_KEY` value from `frontend_app/.env`; configure
`OPENROUTER_API_KEY` only in `backend_services/service_chatbot/.env`.
