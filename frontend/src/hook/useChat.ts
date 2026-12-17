import { useReducer, useRef } from 'react';
import type { MessageT } from '../types/chat';
import { ChatMessageTypeEnumValue } from '../enums/ChatMessageTypeEnum';
import { chatStream } from '../api/ChatStream';
import { deleteChat } from '@/api/Chat';
import type { ChatEventData } from '@/contract/events';
import { ConversationActionTypeEnumValue } from '@/enums/reducer/ConversationActionTypeEnum';
import { StreamEndReasonEnumValue, type StreamEndReasonEnum } from '@/enums/StreamEndReasonEnum';
import { conversationReducer, createConversationState } from '@/reducer/ConversationReducer';

export function useChat() {
  const [state, dispatch] = useReducer(conversationReducer, undefined, () =>
    createConversationState(crypto.randomUUID()),
  );
  const abortController = useRef<AbortController | undefined>(undefined);
  const { conversationId, messages, error, notice, isStreaming, input } = state;

  const dispatchEvent = (event: ChatEventData) => {
    switch (event.type) {
      case ChatMessageTypeEnumValue.TEXT_DELTA:
        dispatch({
          type: ConversationActionTypeEnumValue.TEXT_DELTA,
          conversationId,
          messageId: crypto.randomUUID(),
          event,
        });
        break;
      case ChatMessageTypeEnumValue.TOOL_CALL:
        dispatch({
          type: ConversationActionTypeEnumValue.TOOL_CALL,
          conversationId,
          toolCalls: event.tool_calls.map((toolCall) => ({
            messageId: crypto.randomUUID(),
            toolCall,
          })),
        });
        break;
      case ChatMessageTypeEnumValue.TOOL_RESULT:
        dispatch({ type: ConversationActionTypeEnumValue.TOOL_RESULT, conversationId, event });
        break;
      case ChatMessageTypeEnumValue.CONTEXT:
        dispatch({
          type: ConversationActionTypeEnumValue.CONTEXT,
          conversationId,
          message: event.message,
        });
        break;
      case ChatMessageTypeEnumValue.ERROR:
        dispatch({
          type: ConversationActionTypeEnumValue.ERROR,
          conversationId,
          message: event.message,
        });
        break;
      case ChatMessageTypeEnumValue.DONE:
        break;
    }
  };

  const sendMessage = async (message: Omit<MessageT, 'id'> & { message: { type: 'user' } }) => {
    const content = message.message.content.trim();
    if (abortController.current || !content) return;

    const controller = new AbortController();
    abortController.current = controller;
    let reason: StreamEndReasonEnum = StreamEndReasonEnumValue.COMPLETED;
    const onEvent = (event: ChatEventData) => {
      if (event.type === ChatMessageTypeEnumValue.ERROR) reason = StreamEndReasonEnumValue.ERROR;
      dispatchEvent(event);
    };

    dispatch({
      type: ConversationActionTypeEnumValue.TURN_STARTED,
      conversationId,
      messageId: crypto.randomUUID(),
      content,
    });
    try {
      await chatStream(conversationId, content, onEvent, controller.signal);
      if (controller.signal.aborted) reason = StreamEndReasonEnumValue.STOPPED;
    } catch (e) {
      reason = StreamEndReasonEnumValue.ERROR;
      dispatch({
        type: ConversationActionTypeEnumValue.ERROR,
        conversationId,
        message: e instanceof Error ? e.message : 'Une erreur est survenue',
      });
    } finally {
      abortController.current = undefined;
      dispatch({ type: ConversationActionTypeEnumValue.STREAM_ENDED, conversationId, reason });
    }
  };

  const stopMessage = () => {
    abortController.current?.abort();
  };

  const setInput = (newInput: string) => {
    dispatch({
      type: ConversationActionTypeEnumValue.INPUT_CHANGED,
      conversationId,
      input: newInput,
    });
  };

  const resetConversation = async () => {
    abortController.current?.abort();
    dispatch({
      type: ConversationActionTypeEnumValue.RESET,
      conversationId: crypto.randomUUID(),
    });
    try {
      await deleteChat(conversationId);
    } catch (e) {
      console.error(e);
    }
  };

  return {
    conversationId,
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
