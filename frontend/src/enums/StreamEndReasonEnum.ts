export const StreamEndReasonEnumValue = {
  COMPLETED: 'completed',
  STOPPED: 'stopped',
  ERROR: 'error',
} as const;

export type StreamEndReasonEnum =
  (typeof StreamEndReasonEnumValue)[keyof typeof StreamEndReasonEnumValue];
