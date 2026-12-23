import { useFetch } from '@/hooks/useFetch';
import { formatReportName } from '@/lib/format';
import { cn } from '@/lib/utils';

interface ReportListProps {
  load: (signal: AbortSignal) => Promise<string[]>;
  selectedName: string | null;
  onSelect: (name: string) => void;
}

export function ReportList({ load, selectedName, onSelect }: ReportListProps) {
  const state = useFetch(load);

  if (state.status === 'loading') return <p className="text-sm">Chargement…</p>;
  if (state.status === 'error') return <p className="text-sm text-destructive">{state.message}</p>;
  if (state.data.length === 0) return <p className="text-sm">Aucun rapport.</p>;

  return (
    <ul className="flex flex-col gap-1">
      {state.data.map((name) => {
        const { dataset, date } = formatReportName(name);
        return (
          <li key={name}>
            <button
              type="button"
              aria-current={name === selectedName}
              onClick={() => onSelect(name)}
              className={cn(
                'w-full cursor-pointer rounded-lg px-3 py-2 text-left hover:bg-muted',
                name === selectedName && 'bg-muted ring-1 ring-ring',
              )}
            >
              <span className="block text-sm font-medium">{date}</span>
              <span className="block truncate text-xs text-muted-foreground">{dataset}</span>
            </button>
          </li>
        );
      })}
    </ul>
  );
}
