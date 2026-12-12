import { describe, expect, it } from 'vitest';
import {
  canSend,
  conversationReducer,
  createConversationState,
} from '@/reducer/ConversationReducer';
import {
  TOOL_CALL_ERROR_FROM_STREAM,
  TOOL_CALL_INTERRUPTED,
  TOOL_CALL_NO_RESULT,
} from '@/reducer/ConversationReducer.label';
import { StreamEndReasonEnumValue, type StreamEndReasonEnum } from '@/enums/StreamEndReasonEnum';
import {
  ConversationActionTypeEnumValue,
  type ConversationActionTypeEnum,
} from '@/enums/reducer/ConversationActionTypeEnum';
import { ToolResultStatusEnumValue } from '@/enums/ToolResultStatusEnum';
import { ChatMessageTypeEnumValue } from '@/enums/ChatMessageTypeEnum';
import type { ToolResultMessageErrorT } from '@/types/chat';
import type { ConversationActionT, ConversationStateT } from '@/types/reducer/ConversationReducer';
import { assistantMessage, toolMessage, userMessage } from '@/test/fixture/message';
import { makeJobPostingReply } from '@/test/fixture/tools/jobPosting';
import { deepFreeze } from '@/test/utils/deepFreeze';

const CONVERSATION_ID = 'conversation-1';

const reduce = (state: ConversationStateT, action: ConversationActionT): ConversationStateT =>
  conversationReducer(deepFreeze(state), action);

const makeState = (overrides: Partial<ConversationStateT> = {}): ConversationStateT => ({
  conversationId: CONVERSATION_ID,
  messages: [],
  input: '',
  error: '',
  notice: '',
  isStreaming: false,
  ...overrides,
});

const streamingState = (overrides: Partial<ConversationStateT> = {}): ConversationStateT =>
  makeState({ isStreaming: true, messages: [userMessage('u1', 'Salut')], ...overrides });

type ConversationActionByTypeT = {
  [K in Exclude<ConversationActionTypeEnum, typeof ConversationActionTypeEnumValue.RESET>]: Extract<
    ConversationActionT,
    { type: K }
  >;
};

const makeActionsByType = (conversationId: string): ConversationActionByTypeT => ({
  [ConversationActionTypeEnumValue.SEND]: {
    type: ConversationActionTypeEnumValue.SEND,
    conversationId,
    messageId: 'u2',
    content: 'Encore',
  },
  [ConversationActionTypeEnumValue.INPUT_CHANGED]: {
    type: ConversationActionTypeEnumValue.INPUT_CHANGED,
    conversationId,
    input: 'Bonjour',
  },
  [ConversationActionTypeEnumValue.TEXT_DELTA]: {
    type: ConversationActionTypeEnumValue.TEXT_DELTA,
    conversationId,
    messageId: 'a1',
    event: { type: ChatMessageTypeEnumValue.TEXT_DELTA, text: 'Bon' },
  },
  [ConversationActionTypeEnumValue.TOOL_CALL]: {
    type: ConversationActionTypeEnumValue.TOOL_CALL,
    conversationId,
    toolCalls: [{ messageId: 'm1', toolCall: { id: 't1', name: 'extract_job_posting' } }],
  },
  [ConversationActionTypeEnumValue.TOOL_RESULT]: {
    type: ConversationActionTypeEnumValue.TOOL_RESULT,
    conversationId,
    event: {
      type: ChatMessageTypeEnumValue.TOOL_RESULT,
      success: true,
      tool_identifier: { id: 't1', name: 'extract_job_posting' },
      tool_reply: makeJobPostingReply(),
    },
  },
  [ConversationActionTypeEnumValue.CONTEXT]: {
    type: ConversationActionTypeEnumValue.CONTEXT,
    conversationId,
    message: '2 messages enlevés',
  },
  [ConversationActionTypeEnumValue.ERROR]: {
    type: ConversationActionTypeEnumValue.ERROR,
    conversationId,
    message: 'Erreur serveur',
  },
  [ConversationActionTypeEnumValue.STREAM_ENDED]: {
    type: ConversationActionTypeEnumValue.STREAM_ENDED,
    conversationId,
    reason: StreamEndReasonEnumValue.STOPPED,
  },
});

describe('createConversationState', () => {
  it("Doit créer un état vide pour l'id donné", () => {
    expect(createConversationState('abc')).toEqual({
      conversationId: 'abc',
      messages: [],
      input: '',
      error: '',
      notice: '',
      isStreaming: false,
    });
  });
});

describe('canSend', () => {
  it.each([
    { label: 'contenu valide, pas de flux', isStreaming: false, content: 'Salut', expected: true },
    { label: 'flux en cours', isStreaming: true, content: 'Salut', expected: false },
    { label: 'contenu blanc', isStreaming: false, content: '   ', expected: false },
  ])('$label -> $expected', ({ isStreaming, content, expected }) => {
    expect(canSend(makeState({ isStreaming }), content)).toBe(expected);
  });
});

describe('SEND', () => {
  it("Doit ajouter la question avec l'id fourni, vider error/notice et démarrer le flux", () => {
    const state = makeState({
      error: 'ancienne erreur',
      notice: 'ancienne notice',
      input: 'brouillon',
    });

    const next = reduce(state, {
      type: ConversationActionTypeEnumValue.SEND,
      conversationId: CONVERSATION_ID,
      messageId: 'u1',
      content: 'Salut',
    });

    expect(next).toEqual({
      ...state,
      error: '',
      notice: '',
      isStreaming: true,
      messages: [userMessage('u1', 'Salut')],
    });
  });

  it('Doit enlever les espaces autour de la question', () => {
    const next = reduce(makeState(), {
      type: ConversationActionTypeEnumValue.SEND,
      conversationId: CONVERSATION_ID,
      messageId: 'u1',
      content: '   Salut   ',
    });

    expect(next.messages).toEqual([userMessage('u1', 'Salut')]);
  });

  it('Doit ignorer un envoi pendant un flux', () => {
    const state = streamingState();

    const next = reduce(state, {
      type: ConversationActionTypeEnumValue.SEND,
      conversationId: CONVERSATION_ID,
      messageId: 'u2',
      content: 'Encore',
    });

    expect(next).toBe(state);
  });
});

describe('INPUT_CHANGED', () => {
  it("Doit remplacer l'input", () => {
    const next = reduce(makeState(), {
      type: ConversationActionTypeEnumValue.INPUT_CHANGED,
      conversationId: CONVERSATION_ID,
      input: 'Bonjour',
    });

    expect(next.input).toBe('Bonjour');
  });
});

describe('TEXT_DELTA', () => {
  it("Doit créer la bulle de l'assistant avec l'id fourni puis concaténer en gardant cet id", () => {
    const first = reduce(streamingState(), {
      type: ConversationActionTypeEnumValue.TEXT_DELTA,
      conversationId: CONVERSATION_ID,
      messageId: 'a1',
      event: { type: ChatMessageTypeEnumValue.TEXT_DELTA, text: 'Bon' },
    });
    const second = reduce(first, {
      type: ConversationActionTypeEnumValue.TEXT_DELTA,
      conversationId: CONVERSATION_ID,
      messageId: 'ignored',
      event: { type: ChatMessageTypeEnumValue.TEXT_DELTA, text: 'jour' },
    });

    expect(second.messages).toEqual([
      userMessage('u1', 'Salut'),
      assistantMessage('a1', 'Bonjour'),
    ]);
  });

  it("Doit créer une nouvelle bulle de l'assistant après un outil", () => {
    const state = streamingState({
      messages: [userMessage('u1', 'Salut'), assistantMessage('a1', 'Avant'), toolMessage('t1')],
    });

    const next = reduce(state, {
      type: ConversationActionTypeEnumValue.TEXT_DELTA,
      conversationId: CONVERSATION_ID,
      messageId: 'a2',
      event: { type: ChatMessageTypeEnumValue.TEXT_DELTA, text: 'Après' },
    });

    expect(next.messages).toEqual([
      userMessage('u1', 'Salut'),
      assistantMessage('a1', 'Avant'),
      toolMessage('t1'),
      assistantMessage('a2', 'Après'),
    ]);
  });
});

describe('TOOL_CALL', () => {
  it('Doit ajouter un message outil en attente par appel, avec les ids fournis', () => {
    const next = reduce(streamingState(), {
      type: ConversationActionTypeEnumValue.TOOL_CALL,
      conversationId: CONVERSATION_ID,
      toolCalls: [
        { messageId: 'm1', toolCall: { id: 't1', name: 'extract_job_posting' } },
        { messageId: 'm2', toolCall: { id: 't2', name: 'extract_job_posting' } },
      ],
    });

    expect(next.messages.slice(1)).toEqual([
      { id: 'm1', message: { ...toolMessage('t1').message } },
      { id: 'm2', message: { ...toolMessage('t2').message } },
    ]);
  });
});

describe('TOOL_RESULT', () => {
  it("Doit renseigner seulement l'outil dont l'id correspond", () => {
    const state = streamingState({
      messages: [userMessage('u1'), toolMessage('t1'), toolMessage('t2')],
    });

    const next = reduce(state, {
      type: ConversationActionTypeEnumValue.TOOL_RESULT,
      conversationId: CONVERSATION_ID,
      event: {
        type: ChatMessageTypeEnumValue.TOOL_RESULT,
        success: true,
        tool_identifier: { id: 't2', name: 'extract_job_posting' },
        tool_reply: makeJobPostingReply(),
      },
    });

    expect(next.messages).toEqual([
      userMessage('u1'),
      toolMessage('t1'),
      toolMessage('t2', 'extract_job_posting', {
        status: ToolResultStatusEnumValue.SUCCEEDED,
        toolReply: makeJobPostingReply(),
      }),
    ]);
  });

  it("Doit renseigner l'échec de l'outil avec son message", () => {
    const state = streamingState({ messages: [userMessage('u1'), toolMessage('t1')] });

    const next = reduce(state, {
      type: ConversationActionTypeEnumValue.TOOL_RESULT,
      conversationId: CONVERSATION_ID,
      event: {
        type: ChatMessageTypeEnumValue.TOOL_RESULT,
        success: false,
        tool_identifier: { id: 't1', name: 'extract_job_posting' },
        message: 'boom',
      },
    });

    expect(next.messages).toEqual([
      userMessage('u1'),
      toolMessage('t1', 'extract_job_posting', {
        status: ToolResultStatusEnumValue.FAILED,
        message: 'boom',
      }),
    ]);
  });

  it("Ne doit rien changer pour un résultat dont aucun outil ne porte l'id", () => {
    const state = streamingState({ messages: [userMessage('u1'), toolMessage('t1')] });

    const next = reduce(state, {
      type: ConversationActionTypeEnumValue.TOOL_RESULT,
      conversationId: CONVERSATION_ID,
      event: {
        type: ChatMessageTypeEnumValue.TOOL_RESULT,
        success: true,
        tool_identifier: { id: 'inconnu', name: 'extract_job_posting' },
        tool_reply: makeJobPostingReply(),
      },
    });

    expect(next.messages).toEqual(state.messages);
  });
});

describe('CONTEXT et ERROR', () => {
  it('CONTEXT doit remplir notice', () => {
    const next = reduce(streamingState(), {
      type: ConversationActionTypeEnumValue.CONTEXT,
      conversationId: CONVERSATION_ID,
      message: '2 messages enlevés',
    });

    expect(next.notice).toBe('2 messages enlevés');
  });

  it('ERROR doit remplir error sans arrêter le flux', () => {
    const next = reduce(streamingState(), {
      type: ConversationActionTypeEnumValue.ERROR,
      conversationId: CONVERSATION_ID,
      message: 'Erreur serveur',
    });

    expect(next.error).toBe('Erreur serveur');
    expect(next.isStreaming).toBe(true);
  });
});

describe('STREAM_ENDED', () => {
  it.each<{ reason: StreamEndReasonEnum; expected: ToolResultMessageErrorT }>([
    {
      reason: StreamEndReasonEnumValue.COMPLETED,
      expected: { status: ToolResultStatusEnumValue.NO_CONTENT, message: TOOL_CALL_NO_RESULT },
    },
    {
      reason: StreamEndReasonEnumValue.STOPPED,
      expected: { status: ToolResultStatusEnumValue.INTERRUPTED, message: TOOL_CALL_INTERRUPTED },
    },
    {
      reason: StreamEndReasonEnumValue.ERROR,
      expected: { status: ToolResultStatusEnumValue.FAILED, message: TOOL_CALL_ERROR_FROM_STREAM },
    },
  ])(
    '$reason : doit marquer les outils sans résultat et garder ceux qui en ont un',
    ({ reason, expected }) => {
      const resolved = toolMessage('t1', 'extract_job_posting', {
        status: ToolResultStatusEnumValue.SUCCEEDED,
        toolReply: makeJobPostingReply(),
      });
      const state = streamingState({
        messages: [userMessage('u1'), resolved, toolMessage('t2')],
      });

      const next = reduce(state, {
        type: ConversationActionTypeEnumValue.STREAM_ENDED,
        conversationId: CONVERSATION_ID,
        reason,
      });

      expect(next.isStreaming).toBe(false);
      expect(next.messages).toEqual([
        userMessage('u1'),
        resolved,
        toolMessage('t2', 'extract_job_posting', expected),
      ]);
    },
  );

  it("Doit garder la question si l'assistant a répondu", () => {
    const state = streamingState({
      messages: [userMessage('u1', 'Salut'), assistantMessage('a1', 'Bonjour')],
    });

    const next = reduce(state, {
      type: ConversationActionTypeEnumValue.STREAM_ENDED,
      conversationId: CONVERSATION_ID,
      reason: StreamEndReasonEnumValue.COMPLETED,
    });

    expect(next.messages).toEqual(state.messages);
    expect(next.input).toBe('');
  });

  it('Doit garder la question si seul un outil a été appelé, sans texte', () => {
    const state = streamingState({ messages: [userMessage('u1', 'Salut'), toolMessage('t1')] });

    const next = reduce(state, {
      type: ConversationActionTypeEnumValue.STREAM_ENDED,
      conversationId: CONVERSATION_ID,
      reason: StreamEndReasonEnumValue.ERROR,
    });

    expect(next.messages).toEqual([
      userMessage('u1', 'Salut'),
      toolMessage('t1', 'extract_job_posting', {
        status: ToolResultStatusEnumValue.FAILED,
        message: TOOL_CALL_ERROR_FROM_STREAM,
      }),
    ]);
    expect(next.input).toBe('');
  });

  it.each([
    {
      label: "sans réponse : question retirée et remise dans l'input",
      messages: [userMessage('u1', 'Salut')],
      expectedMessages: [],
      expectedInput: 'Salut',
    },
    {
      label: 'après une réponse partielle : messages gardés',
      messages: [userMessage('u1', 'Salut'), assistantMessage('a1', 'Bon')],
      expectedMessages: [userMessage('u1', 'Salut'), assistantMessage('a1', 'Bon')],
      expectedInput: '',
    },
  ])(
    'ERROR puis fin du flux $label, erreur conservée',
    ({ messages, expectedMessages, expectedInput }) => {
      const afterError = reduce(streamingState({ messages }), {
        type: ConversationActionTypeEnumValue.ERROR,
        conversationId: CONVERSATION_ID,
        message: 'Erreur serveur',
      });

      const next = reduce(afterError, {
        type: ConversationActionTypeEnumValue.STREAM_ENDED,
        conversationId: CONVERSATION_ID,
        reason: StreamEndReasonEnumValue.ERROR,
      });

      expect(next.error).toBe('Erreur serveur');
      expect(next.messages).toEqual(expectedMessages);
      expect(next.input).toBe(expectedInput);
      expect(next.isStreaming).toBe(false);
    },
  );

  it("Doit retirer la question et la remettre dans l'input si rien n'a été reçu", () => {
    const state = streamingState({
      messages: [
        userMessage('u0', 'Avant'),
        assistantMessage('a0', 'Réponse'),
        userMessage('u1', 'Salut'),
      ],
    });

    const next = reduce(state, {
      type: ConversationActionTypeEnumValue.STREAM_ENDED,
      conversationId: CONVERSATION_ID,
      reason: StreamEndReasonEnumValue.STOPPED,
    });

    expect(next.messages).toEqual([userMessage('u0', 'Avant'), assistantMessage('a0', 'Réponse')]);
    expect(next.input).toBe('Salut');
    expect(next.isStreaming).toBe(false);
  });

  it("Doit retirer la question si seul un CONTEXT est arrivé (le back n'enregistre pas le tour)", () => {
    const afterContext = reduce(streamingState(), {
      type: ConversationActionTypeEnumValue.CONTEXT,
      conversationId: CONVERSATION_ID,
      message: '2 messages enlevés',
    });

    const next = reduce(afterContext, {
      type: ConversationActionTypeEnumValue.STREAM_ENDED,
      conversationId: CONVERSATION_ID,
      reason: StreamEndReasonEnumValue.COMPLETED,
    });

    expect(next.messages).toEqual([]);
    expect(next.input).toBe('Salut');
  });
});

describe('Conversation ciblée', () => {
  it.each(Object.values(makeActionsByType('ancienne-conversation')))(
    "Doit ignorer l'action $type d'une autre conversation",
    (action) => {
      const state = streamingState({ messages: [userMessage('u1'), toolMessage('t1')] });

      const next = reduce(state, action);

      expect(next).toBe(state);
    },
  );
});

describe('RESET', () => {
  it("Doit repartir d'un état vide avec le nouvel id, même pendant un flux", () => {
    const state = streamingState({ error: 'e', notice: 'n', input: 'i' });

    const next = reduce(state, {
      type: ConversationActionTypeEnumValue.RESET,
      conversationId: 'conversation-2',
    });

    expect(next).toEqual(makeState({ conversationId: 'conversation-2' }));
  });

  it("Ne doit pas laisser la fin du flux de l'ancienne conversation toucher la nouvelle", () => {
    const reset = reduce(streamingState(), {
      type: ConversationActionTypeEnumValue.RESET,
      conversationId: 'conversation-2',
    });
    const sent = reduce(reset, {
      type: ConversationActionTypeEnumValue.SEND,
      conversationId: 'conversation-2',
      messageId: 'u2',
      content: 'Nouvelle question',
    });

    const next = reduce(sent, {
      type: ConversationActionTypeEnumValue.STREAM_ENDED,
      conversationId: CONVERSATION_ID,
      reason: StreamEndReasonEnumValue.STOPPED,
    });

    expect(next).toBe(sent);
  });
});
