import { useRef, useState } from 'react';
import type { ChatEventDataT, Message } from '../types/chat';
import { ChatMessageTypeEnumValue } from '../enums/ChatMessageTypeEnum';
import { chatStream } from '../api/ChatStream';
import { RoleEnumValue } from '../enums/RoleEnum';

export function useChat() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [notice, setNotice] = useState<string>('');
  const [error, setError] = useState<string>('');
  const [isStreaming, setIsStreaming] = useState<boolean>(false);

  const conversationId = useRef(crypto.randomUUID());
  const onEvent = (event: ChatEventDataT) => {
    switch (event.type) {
      case ChatMessageTypeEnumValue.TEXT_DELTA:
        setMessages((prev) => {
          const assitantMessage: Message | undefined = prev.at(-1);
          if (!assitantMessage) return prev;
          return [
            ...prev.slice(0, -1),
            { ...assitantMessage, content: assitantMessage.content + event.text },
          ];
        });
        break;
      case ChatMessageTypeEnumValue.CONTEXT:
        setNotice(event.message);
        break;
      case ChatMessageTypeEnumValue.ERROR:
        setError(event.message);
        break;
      case ChatMessageTypeEnumValue.DONE:
        break;
    }
  };

  const sendMessage = async (message: Omit<Message, 'role'> & { role: 'user' }) => {
    message.content = message.content.trim();
    if (isStreaming || !message.content) return;
    setError('');
    setNotice('');
    setIsStreaming(true);

    setMessages((prev) => {
      return [
        ...prev,
        { role: RoleEnumValue.USER, content: message.content, id: crypto.randomUUID() },
        { role: RoleEnumValue.ASSISTANT, content: '', id: crypto.randomUUID() },
      ];
    });

    try {
      await chatStream(conversationId.current, message.content, onEvent);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Une erreur est survenue');
    } finally {
      setIsStreaming(false);
    }
  };

  return { messages, error, notice, sendMessage, isStreaming };
}
