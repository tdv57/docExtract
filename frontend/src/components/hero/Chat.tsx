import { useChat } from '@/hook/useChat';
import { useDebug } from '@/hook/useDebug';
import { isDebugEnabled } from '@/lib/debugFlag';
import { ChatInput } from '../card/ChatInput';
import { MessageList } from '../card/MessageList';
import { DebugPanel } from '../debug/DebugPanel';
import { Button } from '@/components/ui/button';
import { Bug, SquarePen } from 'lucide-react';
import { TypeMessageEnumValue } from '@/enums/TypeMessageEnum';

export function Chat() {
  const {
    conversationId,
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
  const debug = useDebug(conversationId, isStreaming);
  const debugEnabled = isDebugEnabled();
  return (
    <div className="flex h-screen">
      <div className="min-w-0 flex-1">
        <div className="mx-auto h-screen w-full px-2 sm:w-3/4 sm:px-0 flex flex-col gap-4">
          <div className="flex gap-2 pt-4">
            <Button variant="outline" size="sm" onClick={resetConversation}>
              <SquarePen /> Nouvelle conversation
            </Button>
            {debugEnabled && (
              <Button
                variant="outline"
                size="sm"
                onClick={debug.toggle}
                aria-pressed={debug.isOpen}
              >
                <Bug /> Debug
              </Button>
            )}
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
      </div>
      {debugEnabled && (
        <DebugPanel
          isOpen={debug.isOpen}
          logs={debug.logs}
          error={debug.error}
          isLoading={debug.isLoading}
          onRefresh={() => void debug.refresh()}
        />
      )}
    </div>
  );
}
