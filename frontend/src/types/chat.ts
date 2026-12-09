import type { ToolIdentifier, ToolReply } from '@/contract/events.generated';
import type { TypeMessageEnumValue } from '@/enums/TypeMessageEnum';

export type ToolResultMessageSuccessT = {
  success: true;
  toolReply: ToolReply;
};

export type ToolResultMessageErrorT = {
  success: false;
  message: string;
};

export type ToolResultMessageT = ToolResultMessageErrorT | ToolResultMessageSuccessT;

export type ToolMessageT = {
  type: typeof TypeMessageEnumValue.TOOL;
  toolCall: ToolIdentifier;
  toolResult: ToolResultMessageT | undefined;
};

export type TextMessageT = {
  type: typeof TypeMessageEnumValue.USER | typeof TypeMessageEnumValue.ASSISTANT;
  content: string;
};

export type MessageT = {
  id: string;
  message: TextMessageT | ToolMessageT;
};
