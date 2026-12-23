import { Markdown } from '@/components/Markdown';
import { OutcomeBadge } from '@/components/OutcomeBadge';
import { ToolArguments } from '@/components/ToolArguments';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { formatCount, formatSeconds } from '@/lib/format';
import { sumTokens, type Side } from '@/lib/reportStats';
import type { AgentTurn, Report, SampleComparison, TurnMessage } from '@/types/report';

interface TurnComparisonProps {
  report: Report;
  comparison: SampleComparison;
}

export function TurnComparison({ report, comparison }: TurnComparisonProps) {
  return (
    <section className="flex flex-col gap-3">
      <h3 className="text-lg font-semibold">Réponses · {comparison.sample_name}</h3>
      <div className="grid items-start gap-4 lg:grid-cols-2">
        <TurnCard report={report} side="first" turn={comparison.first_agent_turn} />
        <TurnCard report={report} side="second" turn={comparison.second_agent_turn} />
      </div>
    </section>
  );
}

function TurnCard({ report, side, turn }: { report: Report; side: Side; turn: AgentTurn }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex flex-wrap items-center justify-between gap-2">
          <OutcomeBadge report={report} outcome={side} />
          <span className="text-xs font-normal text-muted-foreground">
            {formatSeconds(turn.total_seconds)} · entrée{' '}
            {formatCount(sumTokens(turn, 'prompt_tokens'))} · sortie{' '}
            {formatCount(sumTokens(turn, 'completion_tokens'))} (dont{' '}
            {formatCount(sumTokens(turn, 'reasoning_tokens'))} de raisonnement)
          </span>
        </CardTitle>
      </CardHeader>
      <CardContent className="flex flex-col gap-4">
        {turn.error && <p className="text-sm wrap-anywhere text-destructive">{turn.error}</p>}
        {turn.messages.map((message, index) => (
          <MessageView key={index} message={message} />
        ))}
      </CardContent>
    </Card>
  );
}

function MessageView({ message }: { message: TurnMessage }) {
  if (message.role === 'tool') {
    return (
      <details className="text-xs text-muted-foreground">
        <summary className="cursor-pointer">Résultat de l’outil</summary>
        <p className="mt-2 whitespace-pre-wrap wrap-anywhere">{message.content}</p>
      </details>
    );
  }
  return (
    <>
      {message.content && <Markdown>{message.content}</Markdown>}
      {message.role === 'assistant_tool_calls' &&
        message.tool_calls.map((toolCall) => (
          <div key={toolCall.id} className="rounded-lg border bg-muted/50 p-3">
            <p className="mb-2 font-mono text-xs font-semibold">{toolCall.name}</p>
            <ToolArguments json={toolCall.arguments} />
          </div>
        ))}
    </>
  );
}
