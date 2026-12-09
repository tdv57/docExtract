import { EventStreamContentType, fetchEventSource } from '@microsoft/fetch-event-source';
import { beforeEach, expect, it, vi } from 'vitest';
import { chatStream } from '../../api/ChatStream';
import { SseEventEnumValue } from '../../enums/SseEventEnum';
import { ChatMessageTypeEnumValue } from '../../enums/ChatMessageTypeEnum';
import type { ChatEventData } from '@/contract/events.generated';

vi.mock('@microsoft/fetch-event-source', () => ({
  fetchEventSource: vi.fn(),
  EventStreamContentType: 'text/event-stream',
}));

const mockedFES = vi.mocked(fetchEventSource);
const SSE_HEADERS = { 'content-type': EventStreamContentType };

beforeEach(() => mockedFES.mockReset());

const getOptionsFromStreamChat = async ({
  conversationId = 'c1',
  message = 'Bonjour',
  onEvent = vi.fn(),
  signal,
}: {
  conversationId?: string;
  message?: string;
  onEvent?: (e: ChatEventData) => void;
  signal?: AbortSignal;
}) => {
  await chatStream(conversationId, message, onEvent, signal);
  return mockedFES.mock.calls[0][1];
};

it('Envoie la bonne requête', async () => {
  const ctrl = new AbortController();
  await chatStream('c1', 'Bonjour', vi.fn(), ctrl.signal);
  const [url, options] = mockedFES.mock.calls[0];
  expect(url).toBe('/api/chat');
  expect(options.method).toBe('POST');
  expect(options.body).toEqual(JSON.stringify({ conversation_id: 'c1', message: 'Bonjour' }));
  expect(options.signal).toEqual(ctrl.signal);
  expect(options.openWhenHidden).toBe(true);
});

it('Parse le bon message', async () => {
  const onEvent = vi.fn();
  const options = await getOptionsFromStreamChat({ onEvent });
  const sseMessage = {
    id: '',
    event: SseEventEnumValue.CHAT,
    data: JSON.stringify({ type: ChatMessageTypeEnumValue.TEXT_DELTA, text: 'Bonjour' }),
  };
  options.onmessage!(sseMessage);
  expect(onEvent).toHaveBeenCalledWith({
    type: ChatMessageTypeEnumValue.TEXT_DELTA,
    text: 'Bonjour',
  });
});

it('Doit renvoyer une erreur si il en reçoit une', async () => {
  const options = await getOptionsFromStreamChat({});
  const err = new Error('boom');
  expect(() => options.onerror!(err)).toThrow('boom');
});

it("Envoie une erreur lorsque la réponse n'est pas ok", async () => {
  const options = await getOptionsFromStreamChat({});
  await expect(
    options.onopen!(
      new Response('boom', {
        status: 500,
        headers: SSE_HEADERS,
      }),
    ),
  ).rejects.toThrow('Erreur HTTP 500: boom');
});

it("Envoie une erreur lorsque le header n'a pas EventStreamContentType dans son header", async () => {
  const options = await getOptionsFromStreamChat({});
  await expect(
    options.onopen!(
      new Response('boom', {
        status: 200,
      }),
    ),
  ).rejects.toThrow(`Type de contenu inatendu: text/plain;charset=UTF-8`);
});

it('Renvoie undefined lorsque onopen reçoit une réponse valide', async () => {
  const options = await getOptionsFromStreamChat({});
  await expect(
    options.onopen!(
      new Response('', {
        status: 200,
        headers: SSE_HEADERS,
      }),
    ),
  ).resolves.toBeUndefined();
});
