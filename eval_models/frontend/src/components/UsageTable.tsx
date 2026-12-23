import type { ReactNode } from 'react';
import { OutcomeBadge } from '@/components/OutcomeBadge';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import { formatCount, formatModel } from '@/lib/format';
import { getAgentUsage, getJudgeUsage, type UsageTotals } from '@/lib/reportStats';
import type { Report } from '@/types/report';

export function UsageTable({ report }: { report: Report }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Tokens consommés sur tout le run</CardTitle>
      </CardHeader>
      <CardContent>
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Modèle</TableHead>
              <TableHead className="text-right">Appels</TableHead>
              <TableHead className="text-right">Entrée</TableHead>
              <TableHead className="text-right">Sortie</TableHead>
              <TableHead className="text-right">dont raisonnement</TableHead>
              <TableHead className="text-right">Total</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            <UsageRow
              label={<OutcomeBadge report={report} outcome="first" />}
              usage={getAgentUsage(report, 'first')}
            />
            <UsageRow
              label={<OutcomeBadge report={report} outcome="second" />}
              usage={getAgentUsage(report, 'second')}
            />
            <UsageRow
              label={`Juge : ${formatModel(report.judge_model)}`}
              usage={getJudgeUsage(report)}
            />
          </TableBody>
        </Table>
      </CardContent>
    </Card>
  );
}

function UsageRow({ label, usage }: { label: ReactNode; usage: UsageTotals }) {
  return (
    <TableRow className="tabular-nums">
      <TableCell>
        {label}
        {usage.callsWithoutUsage > 0 && (
          <span className="ml-2 text-xs text-muted-foreground">
            usage non enregistré pour {usage.callsWithoutUsage} appel(s)
          </span>
        )}
      </TableCell>
      <TableCell className="text-right">{formatCount(usage.calls)}</TableCell>
      <TableCell className="text-right">{formatCount(usage.prompt)}</TableCell>
      <TableCell className="text-right">{formatCount(usage.completion)}</TableCell>
      <TableCell className="text-right">{formatCount(usage.reasoning)}</TableCell>
      <TableCell className="text-right font-semibold">{formatCount(usage.total)}</TableCell>
    </TableRow>
  );
}
