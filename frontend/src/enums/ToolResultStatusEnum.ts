export const ToolResultStatusEnumValue = {
  SUCCEEDED: 'succeeded',
  FAILED: 'failed',
  INTERRUPTED: 'interrupted',
  NO_CONTENT: 'no_content',
} as const;

export type ToolResultStatusEnum =
  (typeof ToolResultStatusEnumValue)[keyof typeof ToolResultStatusEnumValue];
