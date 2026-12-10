import type { VariantProps } from 'class-variance-authority';
import { Badge, type badgeVariants } from '@/components/ui/badge';
import type { ToolCallStatusEnum } from '@/enums/ToolCallStatusEnum';
import { TOOL_CALL_STATUS_LABELS } from '@/service/ToolMessageService.label';

type BadgeVariantT = NonNullable<VariantProps<typeof badgeVariants>['variant']>;

const TOOL_CALL_STATUS_VARIANTS: Record<ToolCallStatusEnum, BadgeVariantT> = {
  pending: 'neutral',
  succeeded: 'success',
  failed: 'danger',
  interrupted: 'warning',
  no_content: 'contrast',
};

type ToolStatusBadgePropsT = {
  status: ToolCallStatusEnum;
};

export function ToolStatusBadge({ status }: ToolStatusBadgePropsT) {
  return (
    <Badge variant={TOOL_CALL_STATUS_VARIANTS[status]}>{TOOL_CALL_STATUS_LABELS[status]}</Badge>
  );
}
