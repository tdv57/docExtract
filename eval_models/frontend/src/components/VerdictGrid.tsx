import { OutcomeBadge } from '@/components/OutcomeBadge';
import { Card, CardContent } from '@/components/ui/card';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import { getMetrics, getOutcome } from '@/lib/reportStats';
import { cn } from '@/lib/utils';
import type { Report } from '@/types/report';

export interface Selection {
  sampleName: string;
  metric: string | null;
}

interface VerdictGridProps {
  report: Report;
  selection: Selection | null;
  onSelect: (selection: Selection) => void;
}

export function VerdictGrid({ report, selection, onSelect }: VerdictGridProps) {
  const metrics = getMetrics(report);

  return (
    <Card>
      <CardContent>
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Annonce</TableHead>
              {metrics.map((metric) => (
                <TableHead key={metric}>{metric}</TableHead>
              ))}
            </TableRow>
          </TableHeader>
          <TableBody>
            {report.comparisons.map(({ sample_name: sampleName, judgements }) => (
              <TableRow key={sampleName}>
                <TableCell>
                  <button
                    type="button"
                    onClick={() => onSelect({ sampleName, metric: null })}
                    className={cn(
                      'cursor-pointer font-medium hover:underline',
                      selection?.sampleName === sampleName && 'underline',
                    )}
                  >
                    {sampleName}
                  </button>
                </TableCell>
                {judgements.length === 0 && (
                  <TableCell colSpan={metrics.length} className="text-destructive">
                    Pas de jugement : au moins un des deux tours a échoué
                  </TableCell>
                )}
                {judgements.length > 0 &&
                  metrics.map((metric) => {
                    const judgement = judgements.find((candidate) => candidate.metric === metric);
                    const isSelected =
                      selection?.sampleName === sampleName && selection.metric === metric;
                    return (
                      <TableCell key={metric}>
                        {judgement && (
                          <button
                            type="button"
                            aria-pressed={isSelected}
                            onClick={() => onSelect({ sampleName, metric })}
                            className={cn(
                              'flex cursor-pointer rounded-full hover:opacity-75',
                              isSelected && 'ring-2 ring-foreground ring-offset-2',
                            )}
                          >
                            <OutcomeBadge report={report} outcome={getOutcome(report, judgement)} />
                          </button>
                        )}
                      </TableCell>
                    );
                  })}
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </CardContent>
    </Card>
  );
}
