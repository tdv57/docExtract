import { ToolResultStatusEnumValue } from './ToolResultStatusEnum';

export const ToolCallStatusEnumValue = {
  PENDING: 'pending',
  ...ToolResultStatusEnumValue,
} as const;

export type ToolCallStatusEnum =
  (typeof ToolCallStatusEnumValue)[keyof typeof ToolCallStatusEnumValue];
