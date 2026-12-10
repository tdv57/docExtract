import { useEffect, type ReactNode } from 'react';
import type { ToolReply } from '@/contract/events';
import { JobPostingCard } from './JobPostingCard';

type ToolReplyByTypeT = { [R in ToolReply as R['type']]: R };

type ToolReplyRenderersT = {
  [K in keyof ToolReplyByTypeT]: (reply: ToolReplyByTypeT[K]) => ReactNode;
};

const TOOL_REPLY_RENDERERS: ToolReplyRenderersT = {
  job_posting: (reply) => <JobPostingCard jobPosting={reply.content} />,
};

function renderToolReply<K extends keyof ToolReplyByTypeT>(
  type: K,
  reply: ToolReplyByTypeT[K],
): ReactNode {
  return TOOL_REPLY_RENDERERS[type](reply);
}

type ToolReplyContentPropsT = {
  toolReply: ToolReply;
};

export function ToolReplyContent({ toolReply }: ToolReplyContentPropsT) {
  const { type } = toolReply;
  const isUnexpected = !Object.hasOwn(TOOL_REPLY_RENDERERS, type);

  useEffect(() => {
    if (isUnexpected) console.error(`Réponse d'outil inattendue : ${type}`);
  }, [type, isUnexpected]);

  if (isUnexpected) {
    return (
      <pre className="overflow-x-auto rounded-md bg-muted p-3 text-xs">
        {JSON.stringify(toolReply, null, 2)}
      </pre>
    );
  }
  return renderToolReply(toolReply.type, toolReply);
}
