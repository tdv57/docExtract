export const ConversationActionTypeEnumValue = {
  TURN_STARTED: 'TURN_STARTED',
  INPUT_CHANGED: 'INPUT_CHANGED',
  TEXT_DELTA: 'TEXT_DELTA',
  TOOL_CALL: 'TOOL_CALL',
  TOOL_RESULT: 'TOOL_RESULT',
  CONTEXT: 'CONTEXT',
  ERROR: 'ERROR',
  STREAM_ENDED: 'STREAM_ENDED',
  RESET: 'RESET',
} as const;

export type ConversationActionTypeEnum =
  (typeof ConversationActionTypeEnumValue)[keyof typeof ConversationActionTypeEnumValue];
