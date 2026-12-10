import type { ToolResultEvent } from '@/contract/events.generated';
import { ToolResultStatusEnumValue } from '@/enums/ToolResultStatusEnum';
import type { ToolResultMessageT } from '@/types/chat';

export function fromToolResultEventToToolResultMessage(
  toolResultEvent: ToolResultEvent,
): ToolResultMessageT {
  return toolResultEvent.success
    ? {
        status: ToolResultStatusEnumValue.SUCCEEDED,
        toolReply: toolResultEvent.tool_reply,
      }
    : {
        status: ToolResultStatusEnumValue.FAILED,
        message: toolResultEvent.message,
      };
}
