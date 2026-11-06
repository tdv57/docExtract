export const SseEventEnumValue = {
  CHAT: 'chat',
} as const;

export type SseEventEnum = (typeof SseEventEnumValue)[keyof typeof SseEventEnumValue];
