import type { ToolIdentifier, ToolReply } from '@/contract/events.generated';
import type { ToolResultStatusEnumValue } from '@/enums/ToolResultStatusEnum';
import type { TypeMessageEnumValue } from '@/enums/TypeMessageEnum';

export type ToolResultMessageSuccessT = {
  status: typeof ToolResultStatusEnumValue.SUCCEEDED;
  toolReply: ToolReply;
};

type ErrorStatusT =
  | typeof ToolResultStatusEnumValue.FAILED
  | typeof ToolResultStatusEnumValue.INTERRUPTED
  | typeof ToolResultStatusEnumValue.NO_CONTENT;

export type ToolResultMessageErrorT = {
  status: ErrorStatusT;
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
