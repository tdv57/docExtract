import { TypeMessageEnumValue } from '@/enums/TypeMessageEnum';
import type { MessageT } from '@/types/chat';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { ToolMessage } from './ToolMessage';

type MessagePropsT = {
  message: MessageT;
};

export function Message({ message }: MessagePropsT) {
  const messageValue = message.message;

  if (messageValue.type === TypeMessageEnumValue.TOOL) {
    return (
      <div data-testid={`${message.id}`}>
        <ToolMessage message={messageValue} />
      </div>
    );
  }

  if (messageValue.type === TypeMessageEnumValue.USER) {
    return (
      <div data-testid={`${message.id}`} className="flex justify-end">
        <div className="max-w-[80%] whitespace-pre-wrap rounded-2xl bg-muted px-4 py-2">
          {messageValue.content}
        </div>
      </div>
    );
  }

  return (
    <div data-testid={`${message.id}`} className="prose prose-neutral max-w-none dark:prose-invert">
      <ReactMarkdown remarkPlugins={[remarkGfm]}>{messageValue.content}</ReactMarkdown>
    </div>
  );
}
