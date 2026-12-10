import { TypeMessageEnumValue } from '@/enums/TypeMessageEnum';
import type { MessageT } from '@/types/chat';
import {
  TOOL_MESSAGE_LABELS,
  UNKNOWN_TOOL_MESSAGE_LABEL,
  type ToolMessageLabelT,
} from './MessageService.label';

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

export function isKnownTool(toolName: string): boolean {
  return Object.hasOwn(TOOL_MESSAGE_LABELS, toolName);
}

export function getToolMessageLabel(toolName: string): ToolMessageLabelT {
  return isKnownTool(toolName) ? TOOL_MESSAGE_LABELS[toolName] : UNKNOWN_TOOL_MESSAGE_LABEL;
}
