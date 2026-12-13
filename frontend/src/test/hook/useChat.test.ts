import { beforeEach, expect, it, vi } from 'vitest';
import { chatStream } from '../../api/ChatStream';
import { ChatMessageTypeEnumValue } from '../../enums/ChatMessageTypeEnum';
import { renderHook } from '@testing-library/react';
import { useChat } from '../../hook/useChat';
import {
  TOOL_CALL_ERROR_FROM_STREAM,
  TOOL_CALL_INTERRUPTED,
  TOOL_CALL_NO_RESULT,
} from '@/reducer/ConversationReducer.label';
import { act } from 'react';
import { deleteChat } from '@/api/Chat';
import { TypeMessageEnumValue } from '@/enums/TypeMessageEnum';
import { ToolResultStatusEnumValue } from '@/enums/ToolResultStatusEnum';
import type { ToolMessageT, ToolResultMessageT } from '@/types/chat';
import type { ToolCallEvent, ToolResultEvent } from '@/contract/events';
import { makeJobPostingReply } from '@/test/fixture/tools/jobPosting';
import { getUserMessage } from '@/test/fixture/message';

vi.mock('../../api/ChatStream', () => ({
  chatStream: vi.fn(),
}));
const mockedChatStream = vi.mocked(chatStream);

vi.mock('../../api/Chat', () => ({
  deleteChat: vi.fn(),
}));

const mockedDeleteChat = vi.mocked(deleteChat);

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
      message: {
        type: TypeMessageEnumValue.USER,
        content: '   Salut   ',
      },
    }),
  );

  expect(result.current.messages.length).toBe(2);
  expect(result.current.messages).toEqual([
    expect.objectContaining({ message: { type: TypeMessageEnumValue.USER, content: 'Salut' } }),
    expect.objectContaining({
      message: { type: TypeMessageEnumValue.ASSISTANT, content: 'Bonjour' },
    }),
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

  const message = { type: TypeMessageEnumValue.USER, content: 'Salut' };
  await act(async () => result.current.sendMessage({ message }));

  await act(async () => result.current.sendMessage({ message }));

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

  await act(async () =>
    result.current.sendMessage({ message: { type: TypeMessageEnumValue.USER, content: 'Salut' } }),
  );

  expect(result.current.messages.length).toBe(2);
  expect(result.current.notice).toBe('context message');
});

it("Doit renvoyer une erreur sans message si l'assistant n'a pas répondu", async () => {
  mockedChatStream.mockImplementation(async (_id: string, _message: string, onEvent) => {
    onEvent({ type: ChatMessageTypeEnumValue.ERROR, message: 'error message' });
    onEvent({ type: ChatMessageTypeEnumValue.DONE });
  });

  const { result } = renderHook(() => useChat());

  await act(async () =>
    result.current.sendMessage({ message: { type: TypeMessageEnumValue.USER, content: 'Salut' } }),
  );

  expect(result.current.error).toBe('error message');
  expect(result.current.messages).toEqual([]);
  expect(result.current.input).toBe('Salut');
});

it('Doit remettre la question dans l’input et la retirer des messages si on stoppe sans réponse', async () => {
  mockedChatStream.mockImplementation(
    async (_id: string, _message: string, _onEvent, signal?: AbortSignal) => {
      await new Promise<void>((resolve) => signal?.addEventListener('abort', () => resolve()));
    },
  );

  const { result } = renderHook(() => useChat());

  let sending: Promise<void>;
  act(() => {
    sending = result.current.sendMessage(getUserMessage('Bonjour'));
  });
  act(() => result.current.stopMessage());
  await act(async () => {
    await sending;
  });

  expect(result.current.messages).toEqual([]);
  expect(result.current.input).toBe('Bonjour');
});

it('Ne doit pas remettre la question dans l’input si un outil a été appelé sans texte', async () => {
  mockedChatStream.mockImplementation(async (_id: string, _message: string, onEvent) => {
    onEvent({ type: 'tool_call', tool_calls: [{ id: 't1', name: 'extract_job_posting' }] });
    onEvent({ type: ChatMessageTypeEnumValue.ERROR, message: 'error message' });
  });

  const { result } = renderHook(() => useChat());

  await act(async () => result.current.sendMessage(getUserMessage('Salut')));

  expect(result.current.input).toBe('');
  expect(result.current.messages).toEqual([
    expect.objectContaining({ message: { type: TypeMessageEnumValue.USER, content: 'Salut' } }),
    expect.objectContaining({
      message: expect.objectContaining({ type: TypeMessageEnumValue.TOOL }),
    }),
  ]);
});

it('Ne doit pas remettre l’ancienne question dans l’input après un reset pendant le flux', async () => {
  mockedChatStream.mockImplementation(
    async (_id: string, _message: string, _onEvent, signal?: AbortSignal) => {
      await new Promise<void>((resolve) => signal?.addEventListener('abort', () => resolve()));
    },
  );

  const { result } = renderHook(() => useChat());

  let sending: Promise<void>;
  act(() => {
    sending = result.current.sendMessage(getUserMessage('Bonjour'));
  });
  act(() => {
    result.current.resetConversation();
  });
  await act(async () => {
    await sending;
  });

  expect(result.current.messages).toEqual([]);
  expect(result.current.input).toBe('');
});

it("Doit renvoyer une erreur avec les messages si l'assistant a répondu partiellement", async () => {
  mockedChatStream.mockImplementation(async (_id: string, _message: string, onEvent) => {
    onEvent({ type: ChatMessageTypeEnumValue.TEXT_DELTA, text: 'Bon' });
    onEvent({ type: ChatMessageTypeEnumValue.TEXT_DELTA, text: 'jour' });
    onEvent({ type: ChatMessageTypeEnumValue.ERROR, message: 'error message' });
    onEvent({ type: ChatMessageTypeEnumValue.DONE });
  });

  const { result } = renderHook(() => useChat());

  await act(async () =>
    result.current.sendMessage({ message: { type: TypeMessageEnumValue.USER, content: 'Salut' } }),
  );

  expect(result.current.error).toBe('error message');
  expect(result.current.messages).toEqual([
    expect.objectContaining({ message: { type: TypeMessageEnumValue.USER, content: 'Salut' } }),
    expect.objectContaining({
      message: { type: TypeMessageEnumValue.ASSISTANT, content: 'Bonjour' },
    }),
  ]);
});

it("Doit rattraper l'erreur de chatStream et renvoyer une erreur sans message", async () => {
  mockedChatStream.mockImplementation(async () => {
    throw new Error(`Erreur HTTP 500: error`);
  });

  const { result } = renderHook(() => useChat());
  await act(async () =>
    result.current.sendMessage({ message: { type: TypeMessageEnumValue.USER, content: 'Salut' } }),
  );
  expect(result.current.error).toBe(`Erreur HTTP 500: error`);
  expect(result.current.isStreaming).toBe(false);
});

it('Ne doit pas appeler chatstream si le content est vide', async () => {
  const { result } = renderHook(() => useChat());
  await act(async () =>
    result.current.sendMessage({ message: { type: TypeMessageEnumValue.USER, content: '     ' } }),
  );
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

it('Doit ouvrir un seul flux si on envoie deux messages dans le même rendu', async () => {
  mockedChatStream.mockImplementation(async (_id: string, _message: string, onEvent) => {
    onEvent({ type: ChatMessageTypeEnumValue.TEXT_DELTA, text: 'Bonjour' });
  });

  const { result } = renderHook(() => useChat());
  await act(async () => {
    const { sendMessage } = result.current;
    await Promise.all([
      sendMessage(getUserMessage('Premier')),
      sendMessage(getUserMessage('Second')),
    ]);
  });

  expect(mockedChatStream).toHaveBeenCalledTimes(1);
  expect(result.current.messages).toEqual([
    expect.objectContaining({ message: { type: TypeMessageEnumValue.USER, content: 'Premier' } }),
    expect.objectContaining({
      message: { type: TypeMessageEnumValue.ASSISTANT, content: 'Bonjour' },
    }),
  ]);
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
      new Promise<void>((resolve) => {
        abortSignal = signal;
        abortSignal?.addEventListener('abort', () => resolve());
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

it('Doit ajouter le toolCall sans tool result', async () => {
  const toolChatEvent: ToolCallEvent = {
    type: 'tool_call',
    tool_calls: [{ id: 'test', name: 'test' }],
  };

  const toolCallExpected: ToolMessageT = {
    type: TypeMessageEnumValue.TOOL,
    toolCall: { id: 'test', name: 'test' },
    toolResult: { status: ToolResultStatusEnumValue.NO_CONTENT, message: TOOL_CALL_NO_RESULT },
  };

  mockedChatStream.mockImplementation(async (_id: string, _message: string, onEvent) => {
    onEvent(toolChatEvent);
    onEvent({ type: ChatMessageTypeEnumValue.DONE });
  });

  const { result } = renderHook(() => useChat());

  await act(async () =>
    result.current.sendMessage({ message: { type: TypeMessageEnumValue.USER, content: 'Salut' } }),
  );
  expect(result.current.messages).toEqual([
    expect.objectContaining({ message: { type: TypeMessageEnumValue.USER, content: 'Salut' } }),
    expect.objectContaining({ message: { ...toolCallExpected } }),
  ]);
});

it('Doit mettre à jour le toolCall avec le toolResult qui a réussi', async () => {
  const toolChatEvent: ToolCallEvent = {
    type: 'tool_call',
    tool_calls: [{ id: 'test', name: 'test' }],
  };

  const toolResultEvent: ToolResultEvent = {
    type: 'tool_result',
    success: true,
    tool_identifier: { id: 'test', name: 'test' },
    tool_reply: makeJobPostingReply(),
  };

  const toolResultExpected: ToolResultMessageT = {
    status: ToolResultStatusEnumValue.SUCCEEDED,
    toolReply: makeJobPostingReply(),
  };

  const toolCallExpected: ToolMessageT = {
    type: TypeMessageEnumValue.TOOL,
    toolCall: { id: 'test', name: 'test' },
    toolResult: toolResultExpected,
  };

  mockedChatStream.mockImplementation(async (_id: string, _message: string, onEvent) => {
    onEvent(toolChatEvent);
    onEvent(toolResultEvent);
    onEvent({ type: ChatMessageTypeEnumValue.DONE });
  });

  const { result } = renderHook(() => useChat());

  await act(async () =>
    result.current.sendMessage({ message: { type: TypeMessageEnumValue.USER, content: 'Salut' } }),
  );
  expect(result.current.messages).toEqual([
    expect.objectContaining({ message: { type: TypeMessageEnumValue.USER, content: 'Salut' } }),
    expect.objectContaining({ message: { ...toolCallExpected } }),
  ]);
});

it('Doit mettre à jour le toolCall avec le toolResult qui a raté', async () => {
  const toolChatEvent: ToolCallEvent = {
    type: 'tool_call',
    tool_calls: [{ id: 'test', name: 'test' }],
  };

  const toolResultEvent: ToolResultEvent = {
    type: 'tool_result',
    success: false,
    tool_identifier: { id: 'test', name: 'test' },
    message: 'boom',
  };

  const toolResultExpected: ToolResultMessageT = {
    status: ToolResultStatusEnumValue.FAILED,
    message: 'boom',
  };

  const toolCallExpected: ToolMessageT = {
    type: TypeMessageEnumValue.TOOL,
    toolCall: { id: 'test', name: 'test' },
    toolResult: toolResultExpected,
  };

  mockedChatStream.mockImplementation(async (_id: string, _message: string, onEvent) => {
    onEvent(toolChatEvent);
    onEvent(toolResultEvent);
    onEvent({ type: ChatMessageTypeEnumValue.DONE });
  });

  const { result } = renderHook(() => useChat());

  await act(async () =>
    result.current.sendMessage({ message: { type: TypeMessageEnumValue.USER, content: 'Salut' } }),
  );
  expect(result.current.messages).toEqual([
    expect.objectContaining({ message: { type: TypeMessageEnumValue.USER, content: 'Salut' } }),
    expect.objectContaining({ message: { ...toolCallExpected } }),
  ]);
});

it("Doit pas lancer d'erreurs si le toolCall est pas trouvé", async () => {
  const toolChatEvent: ToolCallEvent = {
    type: 'tool_call',
    tool_calls: [{ id: 'test', name: 'test' }],
  };

  const toolResultEvent: ToolResultEvent = {
    type: 'tool_result',
    success: true,
    tool_identifier: { id: 'test2', name: 'test' },
    tool_reply: makeJobPostingReply(),
  };

  const toolCallExpected: ToolMessageT = {
    type: TypeMessageEnumValue.TOOL,
    toolCall: { id: 'test', name: 'test' },
    toolResult: { status: ToolResultStatusEnumValue.NO_CONTENT, message: TOOL_CALL_NO_RESULT },
  };

  mockedChatStream.mockImplementation(async (_id: string, _message: string, onEvent) => {
    onEvent(toolChatEvent);
    onEvent(toolResultEvent);
    onEvent({ type: ChatMessageTypeEnumValue.DONE });
  });

  const { result } = renderHook(() => useChat());

  await act(async () =>
    result.current.sendMessage({ message: { type: TypeMessageEnumValue.USER, content: 'Salut' } }),
  );
  expect(result.current.messages).toEqual([
    expect.objectContaining({ message: { type: TypeMessageEnumValue.USER, content: 'Salut' } }),
    expect.objectContaining({ message: { ...toolCallExpected } }),
  ]);
});

it('Doit mettre à jour les messages pour un cycle complet', async () => {
  const toolChatEvent: ToolCallEvent = {
    type: 'tool_call',
    tool_calls: [{ id: 'test', name: 'test' }],
  };

  const toolResultEvent: ToolResultEvent = {
    type: 'tool_result',
    success: true,
    tool_identifier: { id: 'test', name: 'test' },
    tool_reply: makeJobPostingReply(),
  };

  const toolResultExpected: ToolResultMessageT = {
    status: ToolResultStatusEnumValue.SUCCEEDED,
    toolReply: makeJobPostingReply(),
  };

  const toolCallExpected: ToolMessageT = {
    type: TypeMessageEnumValue.TOOL,
    toolCall: { id: 'test', name: 'test' },
    toolResult: toolResultExpected,
  };

  mockedChatStream.mockImplementation(async (_id: string, _message: string, onEvent) => {
    onEvent({ type: 'text_delta', text: 'Salut à toi' });
    onEvent(toolChatEvent);
    onEvent(toolResultEvent);
    onEvent({ type: 'text_delta', text: 'Bonjour' });
    onEvent({ type: ChatMessageTypeEnumValue.DONE });
  });

  const { result } = renderHook(() => useChat());

  await act(async () =>
    result.current.sendMessage({ message: { type: TypeMessageEnumValue.USER, content: 'Salut' } }),
  );
  expect(result.current.messages).toEqual([
    expect.objectContaining({ message: { type: TypeMessageEnumValue.USER, content: 'Salut' } }),
    expect.objectContaining({
      message: { type: TypeMessageEnumValue.ASSISTANT, content: 'Salut à toi' },
    }),
    expect.objectContaining({ message: { ...toolCallExpected } }),
    expect.objectContaining({
      message: { type: TypeMessageEnumValue.ASSISTANT, content: 'Bonjour' },
    }),
  ]);
});

it('Doit mettre à jour plusieurs appels de tool call', async () => {
  const toolChatEvent: ToolCallEvent = {
    type: 'tool_call',
    tool_calls: [
      { id: 'test1', name: 'test1' },
      { id: 'test2', name: 'test2' },
    ],
  };

  const toolResultEvent1: ToolResultEvent = {
    type: 'tool_result',
    success: true,
    tool_identifier: { id: 'test1', name: 'test1' },
    tool_reply: makeJobPostingReply(),
  };

  const toolResultEvent2: ToolResultEvent = {
    type: 'tool_result',
    success: true,
    tool_identifier: { id: 'test2', name: 'test2' },
    tool_reply: makeJobPostingReply({ title: 'test' }),
  };

  const toolResultExpected1: ToolResultMessageT = {
    status: ToolResultStatusEnumValue.SUCCEEDED,
    toolReply: makeJobPostingReply(),
  };

  const toolResultExpected2: ToolResultMessageT = {
    status: ToolResultStatusEnumValue.SUCCEEDED,
    toolReply: makeJobPostingReply({ title: 'test' }),
  };

  const toolCallExpected1: ToolMessageT = {
    type: TypeMessageEnumValue.TOOL,
    toolCall: { id: 'test1', name: 'test1' },
    toolResult: toolResultExpected1,
  };

  const toolCallExpected2: ToolMessageT = {
    type: TypeMessageEnumValue.TOOL,
    toolCall: { id: 'test2', name: 'test2' },
    toolResult: toolResultExpected2,
  };

  mockedChatStream.mockImplementation(async (_id: string, _message: string, onEvent) => {
    onEvent(toolChatEvent);
    onEvent(toolResultEvent2);
    onEvent(toolResultEvent1);
    onEvent({ type: ChatMessageTypeEnumValue.DONE });
  });

  const { result } = renderHook(() => useChat());

  await act(async () =>
    result.current.sendMessage({ message: { type: TypeMessageEnumValue.USER, content: 'Salut' } }),
  );
  expect(result.current.messages).toEqual([
    expect.objectContaining({ message: { type: TypeMessageEnumValue.USER, content: 'Salut' } }),
    expect.objectContaining({ message: toolCallExpected1 }),
    expect.objectContaining({ message: toolCallExpected2 }),
  ]);
});

it("Doit indiquer appel interrompu si le toolCall n'a pas eu son result lors de l'interruption du stream", async () => {
  const toolChatEvent: ToolCallEvent = {
    type: 'tool_call',
    tool_calls: [
      { id: 'test1', name: 'test1' },
      { id: 'test2', name: 'test2' },
    ],
  };
  const toolCallExpected1: ToolMessageT = {
    type: TypeMessageEnumValue.TOOL,
    toolCall: { id: 'test1', name: 'test1' },
    toolResult: { status: ToolResultStatusEnumValue.INTERRUPTED, message: TOOL_CALL_INTERRUPTED },
  };
  const toolCallExpected2: ToolMessageT = {
    type: TypeMessageEnumValue.TOOL,
    toolCall: { id: 'test2', name: 'test2' },
    toolResult: { status: ToolResultStatusEnumValue.INTERRUPTED, message: TOOL_CALL_INTERRUPTED },
  };
  mockedChatStream.mockImplementation(
    async (_id: string, _message: string, onEvent, signal?: AbortSignal) => {
      onEvent(toolChatEvent);
      await new Promise<void>((resolve) => signal?.addEventListener('abort', () => resolve()));
    },
  );

  const { result } = renderHook(() => useChat());

  let sending: Promise<void>;
  act(() => {
    sending = result.current.sendMessage(getUserMessage('Salut'));
  });

  const toolBefore = result.current.messages[1];
  act(() => result.current.stopMessage());
  await act(async () => {
    await sending;
  });

  expect(toolBefore.message).toEqual(expect.objectContaining({ toolResult: undefined }));
  expect(result.current.messages[1]).not.toBe(toolBefore);
  expect(result.current.messages[1].message).not.toBe(toolBefore.message);
  expect(result.current.messages).toEqual([
    expect.objectContaining({ message: { type: TypeMessageEnumValue.USER, content: 'Salut' } }),
    expect.objectContaining({ message: toolCallExpected1 }),
    expect.objectContaining({ message: toolCallExpected2 }),
  ]);
});

it("Doit indiquer erreur lors de l'appel si on reçoit un chatEventData Error", async () => {
  const toolChatEvent: ToolCallEvent = {
    type: 'tool_call',
    tool_calls: [
      { id: 'test1', name: 'test1' },
      { id: 'test2', name: 'test2' },
    ],
  };

  const toolCallExpected1: ToolMessageT = {
    type: TypeMessageEnumValue.TOOL,
    toolCall: { id: 'test1', name: 'test1' },
    toolResult: { status: ToolResultStatusEnumValue.FAILED, message: TOOL_CALL_ERROR_FROM_STREAM },
  };
  const toolCallExpected2: ToolMessageT = {
    type: TypeMessageEnumValue.TOOL,
    toolCall: { id: 'test2', name: 'test2' },
    toolResult: { status: ToolResultStatusEnumValue.FAILED, message: TOOL_CALL_ERROR_FROM_STREAM },
  };

  mockedChatStream.mockImplementation(async (_id: string, _message: string, onEvent) => {
    onEvent(toolChatEvent);
    onEvent({ type: ChatMessageTypeEnumValue.ERROR, message: 'Boom' });
  });

  const { result } = renderHook(() => useChat());
  await act(async () =>
    result.current.sendMessage({ message: { type: TypeMessageEnumValue.USER, content: 'Salut' } }),
  );

  expect(result.current.messages).toEqual([
    expect.objectContaining({ message: { type: TypeMessageEnumValue.USER, content: 'Salut' } }),
    expect.objectContaining({ message: toolCallExpected1 }),
    expect.objectContaining({ message: toolCallExpected2 }),
  ]);
});

it("Doit indiquer erreur lors de l'appel si il y a une erreur non expectée durant le stream", async () => {
  const toolChatEvent: ToolCallEvent = {
    type: 'tool_call',
    tool_calls: [
      { id: 'test1', name: 'test1' },
      { id: 'test2', name: 'test2' },
    ],
  };

  const toolCallExpected1: ToolMessageT = {
    type: TypeMessageEnumValue.TOOL,
    toolCall: { id: 'test1', name: 'test1' },
    toolResult: { status: ToolResultStatusEnumValue.FAILED, message: TOOL_CALL_ERROR_FROM_STREAM },
  };
  const toolCallExpected2: ToolMessageT = {
    type: TypeMessageEnumValue.TOOL,
    toolCall: { id: 'test2', name: 'test2' },
    toolResult: { status: ToolResultStatusEnumValue.FAILED, message: TOOL_CALL_ERROR_FROM_STREAM },
  };

  mockedChatStream.mockImplementation(async (_id: string, _message: string, onEvent) => {
    onEvent(toolChatEvent);
    throw new Error('Boom');
  });

  const { result } = renderHook(() => useChat());
  await act(async () =>
    result.current.sendMessage({ message: { type: TypeMessageEnumValue.USER, content: 'Salut' } }),
  );

  expect(result.current.messages).toEqual([
    expect.objectContaining({ message: { type: TypeMessageEnumValue.USER, content: 'Salut' } }),
    expect.objectContaining({ message: toolCallExpected1 }),
    expect.objectContaining({ message: toolCallExpected2 }),
  ]);
});

it('Doit indiquer aucun résultat reçu si le stream se termine normalement sans tool_result', async () => {
  const toolChatEvent: ToolCallEvent = {
    type: 'tool_call',
    tool_calls: [
      { id: 'test1', name: 'test1' },
      { id: 'test2', name: 'test2' },
    ],
  };
  const toolResultEvent: ToolResultEvent = {
    type: 'tool_result',
    tool_identifier: { id: 'test1', name: 'test1' },
    success: true,
    tool_reply: makeJobPostingReply(),
  };

  mockedChatStream.mockImplementation(async (_id: string, _message: string, onEvent) => {
    onEvent(toolChatEvent);
    onEvent(toolResultEvent);
    onEvent({ type: ChatMessageTypeEnumValue.DONE });
  });

  const { result } = renderHook(() => useChat());
  await act(async () =>
    result.current.sendMessage({ message: { type: TypeMessageEnumValue.USER, content: 'Salut' } }),
  );

  const [, tool1, tool2] = result.current.messages;
  expect((tool1.message as ToolMessageT).toolResult).toEqual(
    expect.objectContaining({ status: ToolResultStatusEnumValue.SUCCEEDED }),
  );
  expect((tool2.message as ToolMessageT).toolResult).toEqual({
    status: ToolResultStatusEnumValue.NO_CONTENT,
    message: TOOL_CALL_NO_RESULT,
  });
  expect(result.current.error).toBe('');
});
