import { Badge } from '@/components/ui/badge';
import { formatModel } from '@/lib/format';
import { OUTCOME_CLASS, OUTCOME_LABEL } from '@/lib/outcomeStyle';
import type { Outcome } from '@/lib/reportStats';
import type { Report } from '@/types/report';

export function OutcomeBadge({ report, outcome }: { report: Report; outcome: Outcome }) {
  return (
    <Badge variant="outline" className={OUTCOME_CLASS[outcome]}>
      {getLabel(report, outcome)}
    </Badge>
  );
}

function getLabel(report: Report, outcome: Outcome): string {
  if (outcome === 'first') return formatModel(report.first_model);
  if (outcome === 'second') return formatModel(report.second_model);
  return OUTCOME_LABEL[outcome];
}
