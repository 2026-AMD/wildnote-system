/** Legacy compatibility shim. All live model requests go through the backend. */
export interface MimoMessage {
  role: 'system' | 'user' | 'assistant';
  content: string;
}

export function mimoConfig() {
  return { key: '', model: '' };
}

export function isMimoAvailable(): boolean {
  return false;
}

export async function mimoChat(
  _messages: MimoMessage[],
): Promise<string> {
  throw new Error('Use the authenticated Wildnote chatbot service.');
}