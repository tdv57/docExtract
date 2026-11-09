import { ScrollArea } from '@/components/ui/scroll-area';
import { RoleEnumValue } from '@/enums/RoleEnum';
import type { MessageT } from '@/types/chat';
import { useEffect, useRef } from 'react';
import { Message } from './Message';

type MessageListPropsT = {
  messages: MessageT[];
  isStreaming: boolean;
};
export function MessageList({ messages, isStreaming }: MessageListPropsT) {
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ block: 'end' });
  }, [messages]);

  const last = messages.at(-1);
  const isWaiting = isStreaming && last?.role === RoleEnumValue.ASSISTANT && last.content === '';

  const visible = messages.filter((m) => !(m.role === RoleEnumValue.ASSISTANT && m.content === ''));

  return (
    <>
      <ScrollArea className="flex-1 min-h-0">
        <div className="flex flex-col mx-auto gap-6 px-4 py-6">
          {visible.map((message) => (
            <Message key={message.id} message={message} />
          ))}
          {isWaiting && (
            <div role="status" aria-label="L'assistant répond" className="flex gap-1">
              <span className="size-2 animate-pulse rounded-full bg-muted-foreground" />
              <span className="size-2 animate-pulse rounded-full bg-muted-foreground [animation-delay:150ms]" />
              <span className="size-2 animate-pulse rounded-full bg-muted-foreground [animation-delay:300ms]" />
            </div>
          )}
          <div ref={bottomRef} />
        </div>
      </ScrollArea>
    </>
  );
}
