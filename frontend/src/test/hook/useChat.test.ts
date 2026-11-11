import { beforeEach, expect, it, vi } from 'vitest';
import { chatStream } from '../../api/ChatStream';
import { ChatMessageTypeEnumValue } from '../../enums/ChatMessageTypeEnum';
import { renderHook } from '@testing-library/react';
import { useChat } from '../../hook/useChat';
import { act } from 'react';
import { RoleEnumValue } from '../../enums/RoleEnum';
import { deleteChat } from '@/api/Chat';

vi.mock('../../api/ChatStream', () => ({
  chatStream: vi.fn(),
}));
const mockedChatStream = vi.mocked(chatStream);

vi.mock('../../api/Chat', () => ({
  deleteChat: vi.fn(),
}));

const mockedDeleteChat = vi.mocked(deleteChat);

const getUserMessage = (content: string) => ({
  id: 'test',
  role: RoleEnumValue.USER,
  content,
});

beforeEach(() => {
  mockedChatStream.mockReset();
});

it('Doit répondre correctement au message si tout est valide', async () => {
  mockedChatStream.mockImplementation(async (_id: string, _message: string, onEvent) => {
    onEvent({ type: ChatMessageTypeEnumValue.TEXT_DELTA, text: 'Bon' });
    onEvent({ type: ChatMessageTypeEnumValue.TEXT_DELTA, text: 'jour' });
    onEvent({ type: ChatMessageTypeEnumValue.DONE });
  });

  const { result } = renderHook(() => useChat());

  await act(async () =>
    result.current.sendMessage({
      role: RoleEnumValue.USER,
      content: '   Salut   ',
    }),
  );

  expect(result.current.messages.length).toBe(2);
  expect(result.current.messages).toEqual([
    expect.objectContaining({ role: RoleEnumValue.USER, content: 'Salut' }),
    expect.objectContaining({ role: RoleEnumValue.ASSISTANT, content: 'Bonjour' }),
  ]);
  expect(mockedChatStream).toHaveBeenCalledWith(
    expect.any(String),
    'Salut',
    expect.any(Function),
    expect.any(AbortSignal),
  );
});

it('Doit appeler chatstream avec le même conversationId', async () => {
  const { result } = renderHook(() => useChat());

  await act(async () => result.current.sendMessage({ role: RoleEnumValue.USER, content: 'Salut' }));

  await act(async () => result.current.sendMessage({ role: RoleEnumValue.USER, content: 'Salut' }));

  expect(mockedChatStream.mock.calls[0][0]).toBe(mockedChatStream.mock.calls[1][0]);
});

it('Doit faire passer isStreaming à true puis à false', async () => {
  let finishStream: () => void;
  mockedChatStream.mockImplementation(
    () =>
      new Promise<void>((resolve) => {
        finishStream = resolve;
      }),
  );

  const { result } = renderHook(() => useChat());
  expect(result.current.isStreaming).toBe(false);

  let sending: Promise<void>;
  act(() => {
    sending = result.current.sendMessage(getUserMessage('Bonjour'));
  });

  expect(result.current.isStreaming).toBe(true);

  await act(async () => {
    finishStream();
    await sending;
  });

  expect(result.current.isStreaming).toBe(false);
});

it("Doit passer un signal à chatStream et l'aborter quand on appelle stop", async () => {
  let signalSpied: AbortSignal | undefined;
  mockedChatStream.mockImplementation(
    async (_id: string, _message: string, _onEvent, signal?: AbortSignal) => {
      signalSpied = signal;
      await new Promise<void>((resolve) => signal?.addEventListener('abort', () => resolve()));
    },
  );

  const { result } = renderHook(() => useChat());

  let sending: Promise<void>;
  act(() => {
    sending = result.current.sendMessage(getUserMessage('Bonjour'));
  });
  expect(result.current.isStreaming).toBe(true);
  expect(signalSpied?.aborted).toBe(false);

  act(() => result.current.stopMessage());
  await act(async () => {
    await sending;
  });
  expect(result.current.isStreaming).toBe(false);
  expect(signalSpied?.aborted).toBe(true);
});

it('Doit renseigner un message de notification si il y en a un', async () => {
  mockedChatStream.mockImplementation(async (_id: string, _message: string, onEvent) => {
    onEvent({ type: ChatMessageTypeEnumValue.TEXT_DELTA, text: 'Bon' });
    onEvent({ type: ChatMessageTypeEnumValue.TEXT_DELTA, text: 'jour' });
    onEvent({ type: ChatMessageTypeEnumValue.CONTEXT, message: 'context message' });
    onEvent({ type: ChatMessageTypeEnumValue.DONE });
  });

  const { result } = renderHook(() => useChat());

  await act(async () => result.current.sendMessage({ role: RoleEnumValue.USER, content: 'Salut' }));

  expect(result.current.messages.length).toBe(2);
  expect(result.current.notice).toBe('context message');
});

it("Doit renvoyer une erreur sans message si l'assistant n'a pas répondu", async () => {
  mockedChatStream.mockImplementation(async (_id: string, _message: string, onEvent) => {
    onEvent({ type: ChatMessageTypeEnumValue.ERROR, message: 'error message' });
    onEvent({ type: ChatMessageTypeEnumValue.DONE });
  });

  const { result } = renderHook(() => useChat());

  await act(async () => result.current.sendMessage({ role: RoleEnumValue.USER, content: 'Salut' }));

  expect(result.current.error).toBe('error message');
  expect(result.current.messages).toEqual([]);
});

it("Doit renvoyer une erreur avec les messages si l'assistant a répondu partiellement", async () => {
  mockedChatStream.mockImplementation(async (_id: string, _message: string, onEvent) => {
    onEvent({ type: ChatMessageTypeEnumValue.TEXT_DELTA, text: 'Bon' });
    onEvent({ type: ChatMessageTypeEnumValue.TEXT_DELTA, text: 'jour' });
    onEvent({ type: ChatMessageTypeEnumValue.ERROR, message: 'error message' });
    onEvent({ type: ChatMessageTypeEnumValue.DONE });
  });

  const { result } = renderHook(() => useChat());

  await act(async () => result.current.sendMessage({ role: RoleEnumValue.USER, content: 'Salut' }));

  expect(result.current.error).toBe('error message');
  expect(result.current.messages).toEqual([
    expect.objectContaining({ role: RoleEnumValue.USER, content: 'Salut' }),
    expect.objectContaining({ role: RoleEnumValue.ASSISTANT, content: 'Bonjour' }),
  ]);
});

it("Doit rattraper l'erreur de chatStream et renvoyer une erreur sans message", async () => {
  mockedChatStream.mockImplementation(async () => {
    throw new Error(`Erreur HTTP 500: error`);
  });

  const { result } = renderHook(() => useChat());
  await act(async () => result.current.sendMessage({ role: RoleEnumValue.USER, content: 'Salut' }));
  expect(result.current.error).toBe(`Erreur HTTP 500: error`);
  expect(result.current.isStreaming).toBe(false);
});

it('Ne doit pas appeler chatstream si le content est vide', async () => {
  const { result } = renderHook(() => useChat());
  await act(async () => result.current.sendMessage({ role: RoleEnumValue.USER, content: '     ' }));
  expect(mockedChatStream).toHaveBeenCalledTimes(0);
});

it('Ne doit pas appeler chatstream si un stream est déjà en cours', async () => {
  let finishStream: () => void;
  mockedChatStream.mockImplementation(
    () =>
      new Promise<void>((resolve) => {
        finishStream = resolve;
      }),
  );

  const { result } = renderHook(() => useChat());
  expect(result.current.isStreaming).toBe(false);
  let sending: Promise<void>;
  act(() => {
    sending = result.current.sendMessage(getUserMessage('Bonjour'));
  });

  expect(result.current.isStreaming).toBe(true);
  mockedChatStream.mockImplementation(async () => {});
  await act(async () => result.current.sendMessage(getUserMessage('Salut')));

  await act(async () => {
    finishStream();
    await sending;
  });

  expect(mockedChatStream).toHaveBeenCalledTimes(1);
});

it("Doit remettre les messages de contexte et d'erreur à 0 au second message", async () => {
  mockedChatStream.mockImplementation(async (_id: string, _message: string, onEvent) => {
    onEvent({ type: ChatMessageTypeEnumValue.ERROR, message: 'error' });
    onEvent({ type: ChatMessageTypeEnumValue.CONTEXT, message: 'context' });
  });

  const { result } = renderHook(() => useChat());
  await act(async () => result.current.sendMessage(getUserMessage('Salut')));

  expect(result.current.error).toBe('error');
  expect(result.current.notice).toBe('context');

  mockedChatStream.mockImplementation(async (_id: string, _message: string, onEvent) => {
    onEvent({ type: ChatMessageTypeEnumValue.TEXT_DELTA, text: 'Bonjour' });
  });

  await act(async () => result.current.sendMessage(getUserMessage('Salut')));

  expect(result.current.error).toBe('');
  expect(result.current.notice).toBe('');
});

it("Ne doit pas générer de message d'erreur sur un AbortError", async () => {
  const abortController = new AbortController();
  mockedChatStream.mockImplementation(async () => {
    abortController.abort();
  });

  const { result } = renderHook(() => useChat());

  await act(async () => result.current.sendMessage(getUserMessage('Salut')));
  expect(result.current.error).toBe('');
  expect(abortController.signal.aborted).toBe(true);
});

it('Doit vider messages, error, notice et input sur un reset', async () => {
  mockedChatStream.mockResolvedValue(undefined);
  const { result } = renderHook(() => useChat());
  await act(async () => {
    await result.current.sendMessage(getUserMessage('Bonjour'));
  });
  act(() => {
    result.current.setInput('Input');
  });
  await act(async () => {
    await result.current.resetConversation();
  });

  expect(result.current.messages).toEqual([]);
  expect(result.current.error).toBe('');
  expect(result.current.notice).toBe('');
  expect(result.current.input).toBe('');
  expect(mockedDeleteChat).toHaveBeenCalledTimes(1);
});

it("Doit appeler deleteChat avec l'ancien id puis utiliser un nouvel id au message suivant", async () => {
  const { result } = renderHook(() => useChat());
  await act(async () => result.current.sendMessage(getUserMessage('Bonjour')));
  await act(async () => result.current.resetConversation());
  await act(async () => result.current.sendMessage(getUserMessage('Bonjour')));
  expect(mockedDeleteChat).toHaveBeenCalledWith(mockedChatStream.mock.calls[0][0]);
  expect(mockedChatStream.mock.calls[0][0]).not.toEqual(mockedChatStream.mock.calls[1][0]);
});

it('Doit stopper le stream en cours avant de réinitialiser', async () => {
  let abortSignal: AbortSignal | undefined;
  mockedChatStream.mockImplementation(
    (_id, _message, _onEvent, signal) =>
      new Promise<void>((_resolve, reject) => {
        abortSignal = signal;
        abortSignal?.addEventListener('abort', () => {
          reject(new DOMException('Aborted', 'AbortError'));
        });
      }),
  );

  const { result } = renderHook(() => useChat());
  expect(result.current.isStreaming).toBe(false);
  let sending: Promise<void>;
  act(() => {
    sending = result.current.sendMessage(getUserMessage('Bonjour'));
  });

  expect(result.current.isStreaming).toBe(true);

  act(() => {
    result.current.resetConversation();
  });

  expect(abortSignal?.aborted).toBe(true);
  await act(async () => {
    await sending;
  });
  expect(result.current.isStreaming).toBe(false);
});

it('Doit tout vider même si deleteChat échoue', async () => {
  mockedChatStream.mockResolvedValue(undefined);
  mockedDeleteChat.mockRejectedValue(new Error('boom'));
  const { result } = renderHook(() => useChat());
  await act(async () => {
    await result.current.sendMessage(getUserMessage('Bonjour'));
  });
  act(() => {
    result.current.setInput('Input');
  });
  await act(async () => {
    await result.current.resetConversation();
  });

  expect(result.current.messages).toEqual([]);
  expect(result.current.error).toBe('');
  expect(result.current.notice).toBe('');
  expect(result.current.input).toBe('');
  expect(mockedDeleteChat).toHaveBeenCalledTimes(1);
});
