import type { ToolReply } from '@/contract/events.generated';
import { JobPostingCard } from './JobPostingCard';

type ToolReplyContentPropsT = {
  toolReply: ToolReply;
};

export function ToolReplyContent({ toolReply }: ToolReplyContentPropsT) {
  switch (toolReply.type) {
    case 'job_posting':
      return <JobPostingCard jobPosting={toolReply.content} />;
    default: {
      const unexpectedType: never = toolReply.type;
      console.error(`Réponse d'outil inattendue : ${unexpectedType}`, toolReply);
      return (
        <pre className="overflow-x-auto rounded-md bg-muted p-3 text-xs">
          {JSON.stringify(toolReply, null, 2)}
        </pre>
      );
    }
  }
}
