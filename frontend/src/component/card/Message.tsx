import { RoleEnumValue } from '@/enums/RoleEnum';
import type { MessageT } from '@/types/chat';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

type MessagePropsT = {
  message: MessageT;
};

export function Message({ message }: MessagePropsT) {
  if (message.role === RoleEnumValue.USER) {
    return (
      <div data-testid={`${message.id}`} className="flex justify-end">
        <div className="max-w-[80%] whitespace-pre-wrap rounded-2xl bg-muted px-4 py-2">
          {message.content}
        </div>
      </div>
    );
  }

  return (
    <div data-testid={`${message.id}`} className="prose prose-neutral max-w-none dark:prose-invert">
      <ReactMarkdown remarkPlugins={[remarkGfm]}>{message.content}</ReactMarkdown>
    </div>
  );
}
