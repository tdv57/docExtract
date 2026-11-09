export const ChatMessageTypeEnumValue = {
  TEXT_DELTA: 'text_delta',
  ERROR: 'error',
  DONE: 'done',
  CONTEXT: 'context',
} as const;

export type ChatMessageTypeEnum =
  (typeof ChatMessageTypeEnumValue)[keyof typeof ChatMessageTypeEnumValue];
