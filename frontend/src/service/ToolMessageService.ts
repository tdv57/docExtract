import type { ToolName } from '@/contract/events';
import { ToolCallStatusEnumValue, type ToolCallStatusEnum } from '@/enums/ToolCallStatusEnum';
import type { ToolResultMessageT } from '@/types/chat';
import {
  TOOL_MESSAGE_LABELS,
  UNKNOWN_TOOL_MESSAGE_LABEL,
  type ToolMessageLabelT,
} from './ToolMessageService.label';

export function getToolCallStatus(toolResult: ToolResultMessageT | undefined): ToolCallStatusEnum {
  return toolResult ? toolResult.status : ToolCallStatusEnumValue.PENDING;
}

export function isKnownTool(toolName: string): toolName is ToolName {
  return Object.hasOwn(TOOL_MESSAGE_LABELS, toolName);
}

export function getToolMessageLabel(toolName: string): ToolMessageLabelT {
  return isKnownTool(toolName) ? TOOL_MESSAGE_LABELS[toolName] : UNKNOWN_TOOL_MESSAGE_LABEL;
}
