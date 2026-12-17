import { RefreshCw } from 'lucide-react';
import { cn } from 'cn';
import { Button } from '@/components/ui/button';
import type { LlmExchangeLog } from '@/contract/debug';
import { useResizableWidth } from '@/hook/ui/useResizableWidth';
import { DebugExchange } from './DebugExchange';
import { DEBUG_PANEL_LABELS } from './DebugPanel.label';

const PANEL_WIDTH = {
  initialWidth: 448,
  minWidth: 320,
  maxWidthRatio: 0.6,
  keyboardStep: 16,
};

type DebugPanelPropsT = {
  isOpen: boolean;
  logs: LlmExchangeLog[];
  error: string | undefined;
  isLoading: boolean;
  onRefresh: () => void;
};

export function DebugPanel({ isOpen, logs, error, isLoading, onRefresh }: DebugPanelPropsT) {
  const { width, minWidth, maxWidth, isResizing, handleProps } = useResizableWidth(PANEL_WIDTH);

  return (
    <aside
      aria-label={DEBUG_PANEL_LABELS.title}
      aria-hidden={!isOpen}
      inert={!isOpen}
      style={{ width: isOpen ? width : 0 }}
      className={cn(
        'relative h-screen shrink-0 overflow-hidden border-l',
        !isResizing && 'transition-[width] duration-300 ease-out motion-reduce:transition-none',
        !isOpen && 'border-l-0',
      )}
    >
      <div
        role="separator"
        aria-orientation="vertical"
        aria-label={DEBUG_PANEL_LABELS.resize}
        aria-valuenow={width}
        aria-valuemin={minWidth}
        aria-valuemax={maxWidth}
        tabIndex={0}
        className={cn(
          'absolute inset-y-0 left-0 z-10 w-1.5 cursor-col-resize touch-none hover:bg-border focus-visible:bg-ring',
          isResizing && 'bg-ring',
        )}
        {...handleProps}
      />
      <div style={{ width }} className="flex h-full flex-col gap-4 p-4">
        <div className="flex items-center justify-between">
          <h2 className="font-semibold">{DEBUG_PANEL_LABELS.title}</h2>
          <Button variant="outline" size="sm" onClick={onRefresh} disabled={isLoading}>
            <RefreshCw className={cn(isLoading && 'animate-spin')} /> {DEBUG_PANEL_LABELS.refresh}
          </Button>
        </div>
        {error && (
          <p
            role="alert"
            className="rounded-md border border-destructive/50 bg-destructive/10 px-3 py-2 text-sm text-destructive"
          >
            {error}
          </p>
        )}
        <div className="flex min-h-0 flex-1 flex-col gap-2 overflow-y-auto">
          {logs.length === 0 && !error && (
            <p className="text-sm text-muted-foreground">{DEBUG_PANEL_LABELS.empty}</p>
          )}
          {logs.map((log) => (
            <DebugExchange key={log.value.id} log={log} />
          ))}
        </div>
      </div>
    </aside>
  );
}
