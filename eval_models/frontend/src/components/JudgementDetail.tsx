import { Markdown } from '@/components/Markdown';
import { OutcomeBadge } from '@/components/OutcomeBadge';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { formatCount, formatExplanation, formatModel } from '@/lib/format';
import { getOtherSide, getOutcome, getPreferredSide, type Side } from '@/lib/reportStats';
import type { JudgeAttempt, Judgement, Report } from '@/types/report';

interface JudgementDetailProps {
  report: Report;
  sampleName: string;
  judgement: Judgement;
}

export function JudgementDetail({ report, sampleName, judgement }: JudgementDetailProps) {
  return (
    <section className="flex flex-col gap-3">
      <h3 className="flex flex-wrap items-center gap-2 text-lg font-semibold">
        {sampleName} · {judgement.metric}
        <OutcomeBadge report={report} outcome={getOutcome(report, judgement)} />
      </h3>
      <div className="grid gap-4 lg:grid-cols-2">
        <AttemptCard report={report} attempt={judgement.first_then_second} shownFirst="first" />
        <AttemptCard report={report} attempt={judgement.second_then_first} shownFirst="second" />
      </div>
    </section>
  );
}

interface AttemptCardProps {
  report: Report;
  attempt: JudgeAttempt;
  shownFirst: Side;
}

function AttemptCard({ report, attempt, shownFirst }: AttemptCardProps) {
  const models = { first: report.first_model, second: report.second_model };
  const firstShownModel = models[shownFirst];
  const secondShownModel = models[getOtherSide(shownFirst)];
  const outcome = getPreferredSide(attempt, shownFirst) ?? 'unjudged';

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex flex-wrap items-center justify-between gap-2 text-sm">
          <span>
            1. {formatModel(firstShownModel)} → 2. {formatModel(secondShownModel)}
          </span>
          <OutcomeBadge report={report} outcome={outcome} />
        </CardTitle>
        <p className="text-xs text-muted-foreground">
          {attempt.usage
            ? `Juge : entrée ${formatCount(attempt.usage.prompt_tokens)} · sortie ${formatCount(attempt.usage.completion_tokens)} (dont ${formatCount(attempt.usage.reasoning_tokens)} de raisonnement)`
            : 'Usage du juge non enregistré'}
        </p>
      </CardHeader>
      <CardContent>
        {attempt.verdict && (
          <Markdown>
            {formatExplanation(attempt.verdict.explanation, firstShownModel, secondShownModel)}
          </Markdown>
        )}
        {attempt.error && <p className="text-sm wrap-anywhere text-destructive">{attempt.error}</p>}
      </CardContent>
    </Card>
  );
}
