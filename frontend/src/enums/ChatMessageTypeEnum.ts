export const ChatMessageTypeEnumValue = {
  TEXT_DELTA: 'text_delta',
  ERROR: 'error',
  DONE: 'done',
  CONTEXT: 'context',
  TOOL_RESULT: 'tool_result',
  TOOL_CALL: 'tool_call',
} as const;

export type ChatMessageTypeEnum =
  (typeof ChatMessageTypeEnumValue)[keyof typeof ChatMessageTypeEnumValue];
