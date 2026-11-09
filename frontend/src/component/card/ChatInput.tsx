import { Button } from '@/components/ui/button';
import { Textarea } from '@/components/ui/textarea';
import { ArrowUp } from 'lucide-react';
import { useState } from 'react';

type ChatInputPropsT = {
  onSend: (message: string) => void;
  disabled?: boolean;
};

export function ChatInput({ onSend, disabled = false }: ChatInputPropsT) {
  const [value, setValue] = useState<string>('');
  const canSend = !!(!disabled && value.trim());

  function submit() {
    if (!canSend) return;
    onSend(value);
    setValue('');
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
            value={value}
            onChange={(e) => setValue(e.target.value)}
            onKeyDown={handleKeyDown}
            rows={1}
          />
          <Button
            type="button"
            size="icon"
            className="absolute bottom-2 right-2 rounded-full"
            disabled={!canSend}
            onClick={() => submit()}
          >
            <ArrowUp />
          </Button>
        </div>
      </div>
    </>
  );
}
