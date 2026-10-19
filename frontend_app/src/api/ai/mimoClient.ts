// mimoClient — gọi MiMo-V2.6 qua OpenRouter (OpenAI-compatible chat completions)
const DEFAULT_MODEL = 'xiaomi/mimo-v2.6-flash';
const ENDPOINT = 'https://openrouter.ai/api/v1/chat/completions';
const DEFAULT_TIMEOUT_MS = 25_000;

export interface MimoMessage {
  role: 'system' | 'user' | 'assistant';
  content: string;
}

export function mimoConfig() {
  const key = (process.env.EXPO_PUBLIC_OPENROUTER_API_KEY ?? '').trim();
  const model =
    (process.env.EXPO_PUBLIC_MIMO_MODEL ?? '').trim() || DEFAULT_MODEL;
  return { key, model };
}

/** Key rỗng → app dùng mock (không gọi mạng) */
export function isMimoAvailable(): boolean {
  return mimoConfig().key.length > 0;
}

export async function mimoChat(
  messages: MimoMessage[],
  opts?: { maxTokens?: number; temperature?: number; timeoutMs?: number },
): Promise<string> {
  const { key, model } = mimoConfig();
  if (!key) throw new Error('MIMO_NO_KEY');

  const controller = new AbortController();
  const timer = setTimeout(
    () => controller.abort(),
    opts?.timeoutMs ?? DEFAULT_TIMEOUT_MS,
  );

  try {
    const res = await fetch(ENDPOINT, {
      method: 'POST',
      signal: controller.signal,
      headers: {
        Authorization: `Bearer ${key}`,
        'Content-Type': 'application/json',
        'X-Title': 'Wildnote',
      },
      body: JSON.stringify({
        model,
        messages,
        max_tokens: opts?.maxTokens ?? 1000,
        temperature: opts?.temperature ?? 0.7,
      }),
    });

    if (!res.ok) throw new Error(`MIMO_HTTP_${res.status}`);

    const data = await res.json();
    const content = data?.choices?.[0]?.message?.content;
    if (typeof content !== 'string' || !content.trim()) {
      throw new Error('MIMO_EMPTY_RESPONSE');
    }
    return content.trim();
  } finally {
    clearTimeout(timer);
  }
}
