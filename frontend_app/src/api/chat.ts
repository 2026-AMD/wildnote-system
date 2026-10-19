// chat — façade chatbot: MiMo-V2.6 (nếu có key) → fallback mock cũ
import { ChatMessage } from '../types/app';
import { isMimoAvailable, mimoChat } from './ai/mimoClient';
import { sendChatMessage as mockSendChatMessage } from './mock/mockApi';

const SYSTEM_PROMPT = [
  "You are the in-app assistant for Wildnote, a citizen-science app where people record plants and wildlife (journal, scans, challenges, XP).",
  'Rules:',
  '- Be friendly and concise: 2-5 sentences unless the user asks for detail.',
  '- Reply in the same language the user writes in (Vietnamese or English).',
  '- Help with plants, wildlife, nature observation tips, and using the app (Scan tab, journal, challenges, XP, badges).',
  '- Image identification runs on a separate model in the Scan tab. Never invent identification results; if asked, tell the user to use the Scan tab.',
  "- If you don't know something, say so briefly.",
].join('\n');

const MAX_HISTORY = 10;

export async function sendChatMessage(
  text: string,
  history: ChatMessage[] = [],
): Promise<ChatMessage> {
  if (!isMimoAvailable()) {
    return mockSendChatMessage(text);
  }

  const messages = [
    { role: 'system' as const, content: SYSTEM_PROMPT },
    ...history.slice(-MAX_HISTORY).map((m) => ({
      role: m.role === 'user' ? ('user' as const) : ('assistant' as const),
      content: m.text,
    })),
    { role: 'user' as const, content: text },
  ];

  const reply = await mimoChat(messages);
  return {
    id: `bot-${Date.now()}`,
    role: 'bot',
    text: reply,
    time: 'Now',
  };
}
