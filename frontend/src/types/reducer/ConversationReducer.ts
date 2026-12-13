import type { TextDelta, ToolIdentifier, ToolResultEvent } from '@/contract/events';
import type { ConversationActionTypeEnumValue } from '@/enums/reducer/ConversationActionTypeEnum';
import type { StreamEndReasonEnum } from '@/enums/StreamEndReasonEnum';
import type { MessageT } from '@/types/chat';

export type ConversationStateT = {
  conversationId: string;
  messages: MessageT[];
  input: string;
  error: string;
  notice: string;
  isStreaming: boolean;
};

type ConversationActionBaseT = {
  conversationId: string;
};

export type TurnStartedActionT = ConversationActionBaseT & {
  type: typeof ConversationActionTypeEnumValue.TURN_STARTED;
  messageId: string;
  content: string;
};

export type InputChangedActionT = ConversationActionBaseT & {
  type: typeof ConversationActionTypeEnumValue.INPUT_CHANGED;
  input: string;
};

export type TextDeltaActionT = ConversationActionBaseT & {
  type: typeof ConversationActionTypeEnumValue.TEXT_DELTA;
  messageId: string;
  event: TextDelta;
};

export type ToolCallActionT = ConversationActionBaseT & {
  type: typeof ConversationActionTypeEnumValue.TOOL_CALL;
  toolCalls: { messageId: string; toolCall: ToolIdentifier }[];
};

export type ToolResultActionT = ConversationActionBaseT & {
  type: typeof ConversationActionTypeEnumValue.TOOL_RESULT;
  event: ToolResultEvent;
};

export type ContextActionT = ConversationActionBaseT & {
  type: typeof ConversationActionTypeEnumValue.CONTEXT;
  message: string;
};

export type ErrorActionT = ConversationActionBaseT & {
  type: typeof ConversationActionTypeEnumValue.ERROR;
  message: string;
};

export type StreamEndedActionT = ConversationActionBaseT & {
  type: typeof ConversationActionTypeEnumValue.STREAM_ENDED;
  reason: StreamEndReasonEnum;
};

export type ResetActionT = ConversationActionBaseT & {
  type: typeof ConversationActionTypeEnumValue.RESET;
};

export type ConversationActionT =
  | TurnStartedActionT
  | InputChangedActionT
  | TextDeltaActionT
  | ToolCallActionT
  | ToolResultActionT
  | ContextActionT
  | ErrorActionT
  | StreamEndedActionT
  | ResetActionT;
