import { useRef, useState } from 'react';
import type { MessageT, ToolResultMessageErrorT } from '../types/chat';
import { ChatMessageTypeEnumValue } from '../enums/ChatMessageTypeEnum';
import { chatStream } from '../api/ChatStream';
import { deleteChat } from '@/api/Chat';
import type {
  ChatEventData,
  TextDelta,
  ToolCallEvent,
  ToolResultEvent,
} from '@/contract/events.generated';
import { TypeMessageEnumValue } from '@/enums/TypeMessageEnum';
import { fromToolResultEventToToolResultMessage } from '@/mapper/MessageMapper';
import { ToolResultStatusEnumValue } from '@/enums/ToolResultStatusEnum';

export const TOOL_CALL_INTERRUPTED = 'Appel interrompu';
export const TOOL_CALL_ERROR_FROM_STREAM = "L'appel a été interrompu par une erreur";
export const TOOL_CALL_NO_RESULT = 'Aucun résultat reçu';

type StreamEndReasonT = 'completed' | 'stopped' | 'error';

const PENDING_TOOL_CALL_RESULT: Record<StreamEndReasonT, ToolResultMessageErrorT> = {
  completed: { status: ToolResultStatusEnumValue.NO_CONTENT, message: TOOL_CALL_NO_RESULT },
  stopped: { status: ToolResultStatusEnumValue.INTERRUPTED, message: TOOL_CALL_INTERRUPTED },
  error: { status: ToolResultStatusEnumValue.FAILED, message: TOOL_CALL_ERROR_FROM_STREAM },
};

export function useChat() {
  const [messages, setMessages] = useState<MessageT[]>([]);
  const [notice, setNotice] = useState<string>('');
  const [error, setError] = useState<string>('');
  const [isStreaming, setIsStreaming] = useState<boolean>(false);
  const [input, setInput] = useState<string>('');
  const abortController = useRef<AbortController | undefined>(undefined);
  const streamEndReason = useRef<StreamEndReasonT>('completed');

  const conversationId = useRef(crypto.randomUUID());
  const handleTextDelta = (event: TextDelta) => {
    setMessages((prev) => {
      const lastMessage: MessageT | undefined = prev.at(-1);
      if (!lastMessage) return prev;
      if (lastMessage.message.type !== TypeMessageEnumValue.ASSISTANT) {
        return [
          ...prev,
          {
            id: crypto.randomUUID(),
            message: { type: TypeMessageEnumValue.ASSISTANT, content: event.text },
          },
        ];
      }
      return [
        ...prev.slice(0, -1),
        {
          ...lastMessage,
          message: {
            type: lastMessage.message.type,
            content: lastMessage.message.content + event.text,
          },
        },
      ];
    });
  };

  const handleToolCall = (event: ToolCallEvent) => {
    setMessages((prev) => {
      if (!prev.at(-1)) return prev;
      return [
        ...prev,
        ...event.tool_calls.map((toolCall) => ({
          id: crypto.randomUUID(),
          message: {
            type: TypeMessageEnumValue.TOOL,
            toolCall: { id: toolCall.id, name: toolCall.name },
            toolResult: undefined,
          },
        })),
      ];
    });
  };

  const handleToolResult = (event: ToolResultEvent) => {
    setMessages((prev) =>
      prev.map((messageWrapper) => {
        const message = messageWrapper.message;
        if (
          message.type !== TypeMessageEnumValue.TOOL ||
          message.toolCall.id !== event.tool_identifier.id
        ) {
          return messageWrapper;
        }
        return {
          ...messageWrapper,
          message: { ...message, toolResult: fromToolResultEventToToolResultMessage(event) },
        };
      }),
    );
  };

  const onEvent = (event: ChatEventData) => {
    switch (event.type) {
      case ChatMessageTypeEnumValue.TEXT_DELTA:
        handleTextDelta(event);
        break;
      case ChatMessageTypeEnumValue.TOOL_CALL:
        handleToolCall(event);
        break;
      case ChatMessageTypeEnumValue.TOOL_RESULT:
        handleToolResult(event);
        break;
      case ChatMessageTypeEnumValue.CONTEXT:
        setNotice(event.message);
        break;
      case ChatMessageTypeEnumValue.ERROR:
        streamEndReason.current = 'error';
        setError(event.message);
        break;
      case ChatMessageTypeEnumValue.DONE:
        break;
    }
  };

  const sendMessage = async (message: Omit<MessageT, 'id'> & { message: { type: 'user' } }) => {
    const content = message.message.content.trim();
    if (isStreaming || !content) return;
    setError('');
    setNotice('');
    setIsStreaming(true);
    streamEndReason.current = 'completed';
    abortController.current = new AbortController();
    setMessages((prev) => {
      return [
        ...prev,
        { message: { type: TypeMessageEnumValue.USER, content }, id: crypto.randomUUID() },
      ];
    });

    const sentConversationId = conversationId.current;
    let hasReceivedContent = false;
    const trackEvent = (event: ChatEventData) => {
      if (
        event.type === ChatMessageTypeEnumValue.TEXT_DELTA ||
        event.type === ChatMessageTypeEnumValue.TOOL_CALL
      ) {
        hasReceivedContent = true;
      }
      onEvent(event);
    };

    try {
      await chatStream(sentConversationId, content, trackEvent, abortController.current.signal);
    } catch (e) {
      streamEndReason.current = 'error';
      setError(e instanceof Error ? e.message : 'Une erreur est survenue');
    } finally {
      setIsStreaming(false);
      markPendingToolCalls(PENDING_TOOL_CALL_RESULT[streamEndReason.current]);
      if (!hasReceivedContent && conversationId.current === sentConversationId) {
        setMessages((prev) => prev.slice(0, -1));
        setInput(content);
      }
    }
  };

  const stopMessage = () => {
    streamEndReason.current = 'stopped';
    abortController.current?.abort();
  };

  const markPendingToolCalls = (toolResult: ToolResultMessageErrorT) => {
    setMessages((prev) =>
      prev.map((messageWrapper) => {
        const message = messageWrapper.message;
        if (message.type !== TypeMessageEnumValue.TOOL || message.toolResult) {
          return messageWrapper;
        }
        return {
          ...messageWrapper,
          message: { ...message, toolResult: { ...toolResult } },
        };
      }),
    );
  };

  const resetParams = () => {
    setMessages([]);
    setError('');
    setNotice('');
    setInput('');
    streamEndReason.current = 'completed';
  };

  const resetConversation = async () => {
    const oldId = conversationId.current;
    conversationId.current = crypto.randomUUID();
    abortController.current?.abort();
    resetParams();
    try {
      await deleteChat(oldId);
    } catch (e) {
      console.error(e);
    }
  };

  return {
    messages,
    error,
    notice,
    sendMessage,
    isStreaming,
    resetConversation,
    stopMessage,
    input,
    setInput,
  };
}
