import { useCallback, useState } from 'react';
import { fetchReport } from '@/api/reports';
import { JudgementDetail } from '@/components/JudgementDetail';
import { ReportSummary } from '@/components/ReportSummary';
import { TurnComparison } from '@/components/TurnComparison';
import { UsageTable } from '@/components/UsageTable';
import { VerdictGrid, type Selection } from '@/components/VerdictGrid';
import { useFetch } from '@/hooks/useFetch';

export function ReportView({ name }: { name: string }) {
  const load = useCallback((signal: AbortSignal) => fetchReport(name, signal), [name]);
  const state = useFetch(load);
  const [selection, setSelection] = useState<Selection | null>(null);

  if (state.status === 'loading') return <p>Chargement…</p>;
  if (state.status === 'error') return <p className="text-destructive">{state.message}</p>;

  const report = state.data;
  const comparison = report.comparisons.find(
    ({ sample_name }) => sample_name === selection?.sampleName,
  );
  const judgement = comparison?.judgements.find(({ metric }) => metric === selection?.metric);

  return (
    <div className="mx-auto flex max-w-7xl flex-col gap-6">
      <ReportSummary report={report} />
      <UsageTable report={report} />
      <VerdictGrid report={report} selection={selection} onSelect={setSelection} />
      {comparison === undefined ? (
        <p className="text-sm text-muted-foreground">
          Clique sur un verdict pour lire les explications du juge, ou sur une annonce pour comparer
          les réponses.
        </p>
      ) : (
        <>
          {judgement && (
            <JudgementDetail
              report={report}
              sampleName={comparison.sample_name}
              judgement={judgement}
            />
          )}
          <TurnComparison report={report} comparison={comparison} />
        </>
      )}
    </div>
  );
}
