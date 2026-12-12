import { ConversationActionTypeEnumValue } from '@/enums/reducer/ConversationActionTypeEnum';
import type { StreamEndReasonEnum } from '@/enums/StreamEndReasonEnum';
import { TypeMessageEnumValue } from '@/enums/TypeMessageEnum';
import { fromToolResultEventToToolResultMessage } from '@/mapper/MessageMapper';
import type { MessageT } from '@/types/chat';
import type {
  ConversationActionT,
  ConversationStateT,
  SendActionT,
  TextDeltaActionT,
  ToolCallActionT,
  ToolResultActionT,
} from '@/types/reducer/ConversationReducer';
import { PENDING_TOOL_CALL_RESULT } from './ConversationReducer.label';

export function createConversationState(conversationId: string): ConversationStateT {
  return {
    conversationId,
    messages: [],
    input: '',
    error: '',
    notice: '',
    isStreaming: false,
  };
}

export function canSend(state: ConversationStateT, content: string): boolean {
  return !state.isStreaming && content.trim() !== '';
}

function send(state: ConversationStateT, action: SendActionT): ConversationStateT {
  if (!canSend(state, action.content)) return state;
  return {
    ...state,
    error: '',
    notice: '',
    isStreaming: true,
    messages: [
      ...state.messages,
      {
        id: action.messageId,
        message: { type: TypeMessageEnumValue.USER, content: action.content.trim() },
      },
    ],
  };
}

function appendTextDelta(messages: MessageT[], action: TextDeltaActionT): MessageT[] {
  const lastMessage = messages.at(-1);
  if (lastMessage?.message.type !== TypeMessageEnumValue.ASSISTANT) {
    return [
      ...messages,
      {
        id: action.messageId,
        message: { type: TypeMessageEnumValue.ASSISTANT, content: action.event.text },
      },
    ];
  }
  return [
    ...messages.slice(0, -1),
    {
      ...lastMessage,
      message: {
        type: lastMessage.message.type,
        content: lastMessage.message.content + action.event.text,
      },
    },
  ];
}

function appendToolCalls(messages: MessageT[], action: ToolCallActionT): MessageT[] {
  return [
    ...messages,
    ...action.toolCalls.map(({ messageId, toolCall }) => ({
      id: messageId,
      message: {
        type: TypeMessageEnumValue.TOOL,
        toolCall: { id: toolCall.id, name: toolCall.name },
        toolResult: undefined,
      },
    })),
  ];
}

function applyToolResult(messages: MessageT[], action: ToolResultActionT): MessageT[] {
  return messages.map((messageWrapper) => {
    const message = messageWrapper.message;
    if (
      message.type !== TypeMessageEnumValue.TOOL ||
      message.toolCall.id !== action.event.tool_identifier.id
    ) {
      return messageWrapper;
    }
    return {
      ...messageWrapper,
      message: { ...message, toolResult: fromToolResultEventToToolResultMessage(action.event) },
    };
  });
}

function markPendingToolCalls(messages: MessageT[], reason: StreamEndReasonEnum): MessageT[] {
  return messages.map((messageWrapper) => {
    const message = messageWrapper.message;
    if (message.type !== TypeMessageEnumValue.TOOL || message.toolResult) {
      return messageWrapper;
    }
    return {
      ...messageWrapper,
      message: { ...message, toolResult: { ...PENDING_TOOL_CALL_RESULT[reason] } },
    };
  });
}

function endStream(state: ConversationStateT, reason: StreamEndReasonEnum): ConversationStateT {
  const messages = markPendingToolCalls(state.messages, reason);
  const lastMessage = messages.at(-1);
  if (lastMessage?.message.type === TypeMessageEnumValue.USER) {
    return {
      ...state,
      isStreaming: false,
      messages: messages.slice(0, -1),
      input: lastMessage.message.content,
    };
  }
  return { ...state, isStreaming: false, messages };
}

export function conversationReducer(
  state: ConversationStateT,
  action: ConversationActionT,
): ConversationStateT {
  if (action.type === ConversationActionTypeEnumValue.RESET) {
    return createConversationState(action.conversationId);
  }
  if (action.conversationId !== state.conversationId) return state;
  switch (action.type) {
    case ConversationActionTypeEnumValue.SEND:
      return send(state, action);
    case ConversationActionTypeEnumValue.INPUT_CHANGED:
      return { ...state, input: action.input };
    case ConversationActionTypeEnumValue.TEXT_DELTA:
      return { ...state, messages: appendTextDelta(state.messages, action) };
    case ConversationActionTypeEnumValue.TOOL_CALL:
      return { ...state, messages: appendToolCalls(state.messages, action) };
    case ConversationActionTypeEnumValue.TOOL_RESULT:
      return { ...state, messages: applyToolResult(state.messages, action) };
    case ConversationActionTypeEnumValue.CONTEXT:
      return { ...state, notice: action.message };
    case ConversationActionTypeEnumValue.ERROR:
      return { ...state, error: action.message };
    case ConversationActionTypeEnumValue.STREAM_ENDED:
      return endStream(state, action.reason);
    default: {
      const unhandled: never = action;
      return unhandled;
    }
  }
}
