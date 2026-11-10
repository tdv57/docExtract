import { Button } from '@/components/ui/button';
import { Textarea } from '@/components/ui/textarea';
import { ArrowUp, SquareIcon } from 'lucide-react';

type ChatInputPropsT = {
  onSend: (message: string) => void;
  onStop: () => void;
  input: string;
  setInput: (input: string) => void;
  isStreaming: boolean;
};

export function ChatInput({ onSend, onStop, isStreaming, input, setInput }: ChatInputPropsT) {
  const canSend = !!(!isStreaming && input.trim());

  function submit() {
    if (!canSend) return;
    onSend(input);
    setInput('');
  }

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) {
      e.preventDefault();
      submit();
    }
  };
  return (
    <>
      <div className="pb-4 gap-6">
        <div className="relative">
          <Textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            rows={1}
          />
          <Button
            type="button"
            size="icon"
            className="absolute bottom-2 right-2 rounded-full"
            disabled={isStreaming ? false : !canSend}
            aria-label={isStreaming ? 'Stop' : 'Send'}
            onClick={isStreaming ? () => onStop() : () => submit()}
          >
            {isStreaming ? <SquareIcon /> : <ArrowUp />}
          </Button>
        </div>
      </div>
    </>
  );
}
