import { useChat } from '@/hook/useChat';
import { ChatInput } from '../card/ChatInput';
import { MessageList } from '../card/MessageList';
import { Button } from '@/components/ui/button';
import { SquarePen } from 'lucide-react';
import { TypeMessageEnumValue } from '@/enums/TypeMessageEnum';

export function Chat() {
  const {
    messages,
    error,
    notice,
    sendMessage,
    isStreaming,
    stopMessage,
    input,
    setInput,
    resetConversation,
  } = useChat();
  return (
    <>
      <div className="mx-auto h-screen w-full px-2 sm:w-3/4 sm:px-0 flex flex-col gap-4">
        <div className="flex pt-4">
          <Button variant="outline" size="sm" onClick={resetConversation}>
            <SquarePen /> Nouvelle conversation
          </Button>
        </div>
        <MessageList messages={messages} isStreaming={isStreaming} />
        {notice && (
          <p className="mx-auto w-full rounded-md border border-amber-500/50 bg-amber-500/10  px-4  py-2 text-md text-amber-700 dark:text-amber-400">
            {notice}
          </p>
        )}
        {error && (
          <p
            role="alert"
            className="mx-auto w-full rounded-md border border-destructive/50 bg-destructive/10 px-4 py-2 text-md text-destructive"
          >
            {error}
          </p>
        )}
        <ChatInput
          onSend={(message: string) =>
            sendMessage({ message: { type: TypeMessageEnumValue.USER, content: message } })
          }
          isStreaming={isStreaming}
          onStop={stopMessage}
          input={input}
          setInput={(message: string) => setInput(message)}
        />
      </div>
    </>
  );
}
