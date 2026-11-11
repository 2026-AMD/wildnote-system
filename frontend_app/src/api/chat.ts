// chat
import { ChatMessage } from '../types/app';
import { sendChatMessage as mockSendChatMessage } from './mock/mockApi';
import { useAuthStore } from '../store/authStore';

import { API_BASE, NGROK_SKIP_HEADERS } from './base';

interface ChatApiResponse {
  conversationId: string;
  message: { id: string; content: string };
}

export interface ChatReply {
  conversationId: string;
  message: ChatMessage;
}

export async function sendChatMessage(
  text: string,
  history: ChatMessage[] = [],
  conversationId?: string | null,
): Promise<ChatReply> {
  if (process.env.EXPO_PUBLIC_USE_MOCK === '1') {
    return {
      conversationId: conversationId ?? '',
      message: await mockSendChatMessage(text),
    };
  }
  void history; // Live history is loaded and persisted by the backend.
  const token = useAuthStore.getState().accessToken;
  if (!API_BASE) throw new Error('API URL is not configured');
  if (!token) throw new Error('Sign in to use the Wildnote assistant.');

  const response = await fetch(`${API_BASE}/chat`, {
    method: 'POST',
    headers: {
      Authorization: `Bearer ${token}`,
      'Content-Type': 'application/json',
      ...NGROK_SKIP_HEADERS,
    },
    body: JSON.stringify({ message: text, conversationId: conversationId || undefined }),
  });
  if (!response.ok) {
    const errorBody = await response.json().catch(() => null) as { detail?: string } | null;
    throw new Error(errorBody?.detail || `Chat service error (${response.status})`);
  }
  const data = (await response.json()) as ChatApiResponse;
  return {
    conversationId: data.conversationId,
    message: {
      id: data.message.id,
      role: 'bot',
      text: data.message.content,
      time: 'Now',
    },
  };
}
