import type { ToolResultEvent } from '@/contract/events.generated';
import type { ToolResultMessageT } from '@/types/chat';

export function fromToolResultEventToToolResultMessage(
  toolResultEvent: ToolResultEvent,
): ToolResultMessageT {
  return toolResultEvent.success
    ? {
        success: toolResultEvent.success,
        toolReply: toolResultEvent.tool_reply,
      }
    : {
        success: toolResultEvent.success,
        message: toolResultEvent.message,
      };
}
