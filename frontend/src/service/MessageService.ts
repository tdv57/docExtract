import { TypeMessageEnumValue } from '@/enums/TypeMessageEnum';
import type { MessageT } from '@/types/chat';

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

export const ASSISTANT_TYPING_LABEL = "L'assistant répond";

export type ToolMessageLabelT = {
  running: string;
  done: string;
};

export const UNKNOWN_TOOL_MESSAGE_LABEL: ToolMessageLabelT = {
  running: "En train d'exécuter un outil",
  done: 'Outil',
};

export const TOOL_MESSAGE_LABELS: Record<string, ToolMessageLabelT> = {
  extract_job_posting: {
    running: "En train d'extraire l'annonce",
    done: "Extraction de l'annonce",
  },
};

export function isKnownTool(toolName: string): boolean {
  return Object.hasOwn(TOOL_MESSAGE_LABELS, toolName);
}

export function getToolMessageLabel(toolName: string): ToolMessageLabelT {
  return isKnownTool(toolName) ? TOOL_MESSAGE_LABELS[toolName] : UNKNOWN_TOOL_MESSAGE_LABEL;
}
