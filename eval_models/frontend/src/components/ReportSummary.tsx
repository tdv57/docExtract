import { OutcomeBadge } from '@/components/OutcomeBadge';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { formatCount, formatDate, formatModel, formatSeconds } from '@/lib/format';
import { countOutcomes, getModelStats, type Side } from '@/lib/reportStats';
import type { Report } from '@/types/report';

export function ReportSummary({ report }: { report: Report }) {
  const counts = countOutcomes(report);

  return (
    <section className="flex flex-col gap-4">
      <header>
        <h2 className="text-xl font-semibold">
          {formatModel(report.first_model)} contre {formatModel(report.second_model)}
        </h2>
        <p className="text-sm text-muted-foreground">
          {formatDate(report.created_at)} · {report.comparisons.length} annonce(s) · juge{' '}
          {formatModel(report.judge_model)} ({report.judge_prompt_name}) · prompt{' '}
          {report.agent_prompt_name}
        </p>
      </header>
      <div className="grid gap-4 md:grid-cols-2">
        <ModelCard report={report} side="first" />
        <ModelCard report={report} side="second" />
      </div>
      <div className="flex flex-wrap items-center gap-x-6 gap-y-2 text-sm">
        <span className="flex items-center gap-2">
          <OutcomeBadge report={report} outcome="tie" /> {counts.tie} : les deux ordres disent
          égalité
        </span>
        <span className="flex items-center gap-2">
          <OutcomeBadge report={report} outcome="disagreement" /> {counts.disagreement} : le verdict
          change avec l’ordre
        </span>
        <span className="flex items-center gap-2">
          <OutcomeBadge report={report} outcome="unjudged" /> {counts.unjudged} : le juge a échoué
        </span>
      </div>
    </section>
  );
}

function ModelCard({ report, side }: { report: Report; side: Side }) {
  const stats = getModelStats(report, side);

  return (
    <Card>
      <CardHeader>
        <CardTitle>
          <OutcomeBadge report={report} outcome={side} />
        </CardTitle>
      </CardHeader>
      <CardContent>
        <dl className="grid grid-cols-2 gap-4 lg:grid-cols-4">
          <Stat label="Victoires" value={formatCount(stats.wins)} />
          <Stat label="Temps médian" value={formatSeconds(stats.medianSeconds)} />
          <Stat label="Tokens de sortie (médiane)" value={formatCount(stats.medianOutputTokens)} />
          <Stat label="dont raisonnement" value={formatCount(stats.medianReasoningTokens)} />
        </dl>
        {stats.failures > 0 && (
          <p className="mt-3 text-sm text-destructive">
            {stats.failures} tour(s) en échec, exclus des médianes
          </p>
        )}
      </CardContent>
    </Card>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex flex-col justify-between">
      <dt className="text-xs text-muted-foreground">{label}</dt>
      <dd className="text-2xl font-semibold tabular-nums">{value}</dd>
    </div>
  );
}
