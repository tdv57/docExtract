export const RoleEnumValue = {
  USER: 'user',
  ASSISTANT: 'assistant',
} as const;

export type RoleEnum = (typeof RoleEnumValue)[keyof typeof RoleEnumValue];
