import { parseStreamEvent } from '@/contract/events';
import type { ChatEventData } from '@/contract/events.generated';
import { EventStreamContentType, fetchEventSource } from '@microsoft/fetch-event-source';

export async function chatStream(
  conversationId: string,
  message: string,
  onEvent: (event: ChatEventData) => void,
  signal?: AbortSignal,
): Promise<void> {
  await fetchEventSource('/api/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ conversation_id: conversationId, message }),
    signal,
    openWhenHidden: true,
    onmessage(msg) {
      const event = parseStreamEvent(JSON.parse(msg.data));
      if (event) onEvent(event);
    },
    onerror(err) {
      throw err;
    },
    async onopen(response) {
      if (!response.ok) {
        throw new Error(`Erreur HTTP ${response.status}: ${await response.text()}`);
      }
      const contentType = response.headers.get('content-type');
      if (!contentType?.startsWith(EventStreamContentType)) {
        throw new Error(`Type de contenu inatendu: ${contentType}`);
      }
    },
  });
}
