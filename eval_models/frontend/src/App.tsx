import { useState } from 'react';
import { RefreshCw } from 'lucide-react';
import { fetchReportNames } from '@/api/reports';
import { ReportList } from '@/components/ReportList';
import { ReportView } from '@/components/ReportView';
import { Button } from '@/components/ui/button';

function App() {
  const [selectedName, setSelectedName] = useState<string | null>(null);
  const [refreshCount, setRefreshCount] = useState(0);

  return (
    <div className="flex h-screen">
      <aside className="flex w-64 shrink-0 flex-col gap-3 overflow-y-auto border-r bg-card p-4">
        <div className="flex items-center justify-between">
          <h1 className="font-semibold">Rapports</h1>
          <Button
            variant="ghost"
            size="icon"
            aria-label="Relire les fichiers"
            title="Relire les fichiers"
            onClick={() => setRefreshCount((count) => count + 1)}
          >
            <RefreshCw />
          </Button>
        </div>
        <ReportList
          key={refreshCount}
          load={fetchReportNames}
          selectedName={selectedName}
          onSelect={setSelectedName}
        />
      </aside>
      <main className="min-w-0 flex-1 overflow-y-auto p-6">
        {selectedName === null ? (
          <p className="text-muted-foreground">Choisis un rapport dans la liste.</p>
        ) : (
          <ReportView key={`${selectedName}-${refreshCount}`} name={selectedName} />
        )}
      </main>
    </div>
  );
}

export default App;
