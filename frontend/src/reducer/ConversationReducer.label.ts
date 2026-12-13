import { StreamEndReasonEnumValue, type StreamEndReasonEnum } from '@/enums/StreamEndReasonEnum';
import { ToolResultStatusEnumValue } from '@/enums/ToolResultStatusEnum';
import type { ToolResultMessageErrorT } from '@/types/chat';

export const TOOL_CALL_INTERRUPTED = 'Appel interrompu';
export const TOOL_CALL_ERROR_FROM_STREAM = "L'appel a été interrompu par une erreur";
export const TOOL_CALL_NO_RESULT = 'Aucun résultat reçu';

export const PENDING_TOOL_CALL_RESULT: Record<StreamEndReasonEnum, ToolResultMessageErrorT> = {
  [StreamEndReasonEnumValue.COMPLETED]: {
    status: ToolResultStatusEnumValue.NO_CONTENT,
    message: TOOL_CALL_NO_RESULT,
  },
  [StreamEndReasonEnumValue.STOPPED]: {
    status: ToolResultStatusEnumValue.INTERRUPTED,
    message: TOOL_CALL_INTERRUPTED,
  },
  [StreamEndReasonEnumValue.ERROR]: {
    status: ToolResultStatusEnumValue.FAILED,
    message: TOOL_CALL_ERROR_FROM_STREAM,
  },
};
