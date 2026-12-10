import { TypeMessageEnumValue } from '@/enums/TypeMessageEnum';
import type { MessageT } from '@/types/chat';

export const ASSISTANT_TYPING_LABEL = "L'assistant répond";

export function displayMessages(messages: MessageT[]): MessageT[] {
  return messages.filter((messageWrapper, index) => {
    const message = messageWrapper.message;
    if (
      message.type !== TypeMessageEnumValue.USER &&
      message.type !== TypeMessageEnumValue.ASSISTANT
    ) {
      return true;
    }
    if (message.content === '') return false;
    if (message.type === TypeMessageEnumValue.ASSISTANT) {
      const nextMessage = messages[index + 1];
      return !nextMessage || nextMessage.message.type === TypeMessageEnumValue.USER;
    }
    return true;
  });
}
