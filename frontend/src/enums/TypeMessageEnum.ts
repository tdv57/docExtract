export const TypeMessageEnumValue = {
  USER: 'user',
  ASSISTANT: 'assistant',
  TOOL: 'tool',
} as const;

export type TypeMessageEnum = (typeof TypeMessageEnumValue)[keyof typeof TypeMessageEnumValue];
