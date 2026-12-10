import { ScrollArea } from '@/components/ui/scroll-area';
import type { MessageT } from '@/types/chat';
import { useEffect, useRef } from 'react';
import { Message } from './Message';
import { TypingIndicator } from './TypingIndicator';
import { TypeMessageEnumValue } from '@/enums/TypeMessageEnum';
import { displayMessages } from '@/service/MessageService';
import { ASSISTANT_TYPING_LABEL } from '@/service/MessageService.label';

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
  const isWaiting =
    isStreaming && last !== undefined && last.message.type !== TypeMessageEnumValue.ASSISTANT;

  return (
    <>
      <ScrollArea className="flex-1 min-h-0">
        <div className="flex flex-col mx-auto gap-6 px-2 py-6 sm:px-4">
          {displayMessages(messages).map((message) => (
            <Message key={message.id} message={message} />
          ))}
          {isWaiting && <TypingIndicator label={ASSISTANT_TYPING_LABEL} />}
          <div ref={bottomRef} />
        </div>
      </ScrollArea>
    </>
  );
}
