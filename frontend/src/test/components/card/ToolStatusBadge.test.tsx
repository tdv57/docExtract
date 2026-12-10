import { ToolStatusBadge } from '@/components/card/ToolStatusBadge';
import { ToolCallStatusEnumValue } from '@/enums/ToolCallStatusEnum';
import { render, screen } from '@testing-library/react';
import { expect, it } from 'vitest';

it.each([
  { status: ToolCallStatusEnumValue.PENDING, label: 'en cours', variant: 'neutral' },
  { status: ToolCallStatusEnumValue.SUCCEEDED, label: 'succès', variant: 'success' },
  { status: ToolCallStatusEnumValue.FAILED, label: 'erreur', variant: 'danger' },
  { status: ToolCallStatusEnumValue.INTERRUPTED, label: 'interrompu', variant: 'warning' },
  { status: ToolCallStatusEnumValue.NO_CONTENT, label: 'aucun contenu', variant: 'contrast' },
])(
  'Affiche « $label » avec le variant $variant pour le statut $status',
  ({ status, label, variant }) => {
    render(<ToolStatusBadge status={status} />);
    expect(screen.getByText(label)).toHaveAttribute('data-variant', variant);
  },
);
