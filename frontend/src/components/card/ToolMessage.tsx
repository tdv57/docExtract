import { useEffect } from 'react';
import type { ToolReply } from '@/contract/events.generated';
import { getToolMessageLabel, isKnownTool } from '@/service/MessageService';
import type { ToolMessageT } from '@/types/chat';
import { TypingIndicator } from './TypingIndicator';

type ToolMessagePropsT = {
  message: ToolMessageT;
};

export function ToolMessage({ message }: ToolMessagePropsT) {
  const toolName = message.toolCall.name;
  const label = getToolMessageLabel(toolName);
  const { toolResult } = message;

  useEffect(() => {
    if (!isKnownTool(toolName)) console.debug(`Aucun libellé pour l'outil ${toolName}`);
  }, [toolName]);

  if (!toolResult) return <ToolMessagePending label={label.running} />;
  if (toolResult.success) {
    return <ToolMessageSuccess label={label.done} toolReply={toolResult.toolReply} />;
  }
  return <ToolMessageError label={label.done} message={toolResult.message} />;
}

function ToolMessagePending({ label }: { label: string }) {
  return (
    <div className="flex items-center gap-2 text-sm text-muted-foreground">
      <span aria-hidden="true">{label}</span>
      <TypingIndicator label={label} />
    </div>
  );
}

function ToolMessageSuccess({ label, toolReply }: { label: string; toolReply: ToolReply }) {
  return (
    <div className="flex flex-col gap-2 text-sm">
      <p>{`${label} : succès`}</p>
      <pre className="overflow-x-auto rounded-md bg-muted p-3 text-xs">
        {JSON.stringify(toolReply, null, 2)}
      </pre>
    </div>
  );
}

function ToolMessageError({ label, message }: { label: string; message: string }) {
  return (
    <div className="flex flex-col gap-1 text-sm text-destructive">
      <p>{`${label} : erreur`}</p>
      <p>{message}</p>
    </div>
  );
}
