import type { VariantProps } from 'class-variance-authority';
import { Badge, type badgeVariants } from '@/components/ui/badge';
import type { LlmExchangeEndReasonEnum, LlmExchangeLog } from '@/contract/debug';
import {
  DEBUG_PANEL_LABELS,
  LLM_AGENT_LABELS,
  LLM_EXCHANGE_END_REASON_LABELS,
} from './DebugPanel.label';

type BadgeVariantT = NonNullable<VariantProps<typeof badgeVariants>['variant']>;

const END_REASON_VARIANTS: Record<LlmExchangeEndReasonEnum, BadgeVariantT> = {
  completed: 'success',
  failed: 'danger',
  interrupted: 'warning',
};

type DebugExchangePropsT = {
  log: LlmExchangeLog;
};

export function DebugExchange({ log }: DebugExchangePropsT) {
  const { value } = log;
  return (
    <details className="rounded-md border text-sm">
      <summary className="flex cursor-pointer flex-wrap items-center gap-2 px-3 py-2">
        <time dateTime={log.created_at} className="text-muted-foreground tabular-nums">
          {new Date(log.created_at).toLocaleTimeString('fr-FR')}
        </time>
        <span className="font-medium">{LLM_AGENT_LABELS[value.agent]}</span>
        <span className="text-muted-foreground">{value.system_prompt_name}</span>
        <span className="text-muted-foreground">{value.request.model}</span>
        <Badge variant={END_REASON_VARIANTS[value.end_reason]}>
          {LLM_EXCHANGE_END_REASON_LABELS[value.end_reason]}
        </Badge>
      </summary>
      <div className="flex flex-col gap-2 border-t px-3 py-2">
        <DebugJson title={DEBUG_PANEL_LABELS.request} value={value.request} />
        <DebugJson title={DEBUG_PANEL_LABELS.response} value={value.response} />
      </div>
    </details>
  );
}

function DebugJson({ title, value }: { title: string; value: unknown }) {
  return (
    <section className="flex flex-col gap-1">
      <h3 className="font-medium">{title}</h3>
      <pre className="max-h-96 overflow-auto rounded bg-muted p-2 text-xs">
        {JSON.stringify(value, null, 2)}
      </pre>
    </section>
  );
}
