import { TypeMessageEnumValue } from '@/enums/TypeMessageEnum';
import type { MessageT, TextMessageT, ToolMessageT, ToolResultMessageT } from '@/types/chat';

export const userMessage = (
  id: string,
  content: string = id,
): MessageT & { message: TextMessageT } => ({
  id,
  message: { type: TypeMessageEnumValue.USER, content },
});

export const assistantMessage = (
  id: string,
  content: string = id,
): MessageT & { message: TextMessageT } => ({
  id,
  message: { type: TypeMessageEnumValue.ASSISTANT, content },
});

export const toolMessage = (
  id: string,
  name: string = 'extract_job_posting',
  toolResult: ToolResultMessageT | undefined = undefined,
): MessageT & { message: ToolMessageT } => ({
  id,
  message: { type: TypeMessageEnumValue.TOOL, toolCall: { id, name }, toolResult },
});

export const getUserMessage = (
  content: string,
): Omit<MessageT, 'id'> & { message: { type: 'user' } } => ({
  message: { type: TypeMessageEnumValue.USER, content },
});
