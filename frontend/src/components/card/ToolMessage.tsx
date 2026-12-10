import { useEffect } from 'react';
import { ToolResultStatusEnumValue } from '@/enums/ToolResultStatusEnum';
import { getToolCallStatus, getToolMessageLabel, isKnownTool } from '@/service/ToolMessageService';
import type { ToolMessageLabelT } from '@/service/ToolMessageService.label';
import type { ToolMessageT, ToolResultMessageT } from '@/types/chat';
import { ToolReplyContent } from './tools/ToolReplyContent';
import { ToolStatusBadge } from './ToolStatusBadge';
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

  return (
    <div className="flex flex-col gap-2 text-sm">
      <ToolMessageHeader label={label} toolResult={toolResult} />
      {toolResult && <ToolMessageResult toolResult={toolResult} />}
    </div>
  );
}

function ToolMessageHeader({
  label,
  toolResult,
}: {
  label: ToolMessageLabelT;
  toolResult: ToolResultMessageT | undefined;
}) {
  return (
    <div className="flex items-center gap-2">
      <span>{label.done}</span>
      <ToolStatusBadge status={getToolCallStatus(toolResult)} />
      {!toolResult && <TypingIndicator label={label.running} />}
    </div>
  );
}

function ToolMessageResult({ toolResult }: { toolResult: ToolResultMessageT }) {
  if (toolResult.status === ToolResultStatusEnumValue.SUCCEEDED) {
    return <ToolReplyContent toolReply={toolResult.toolReply} />;
  }
  return <p className="text-muted-foreground">{toolResult.message}</p>;
}
