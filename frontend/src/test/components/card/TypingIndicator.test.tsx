import { TypingIndicator } from '@/components/card/TypingIndicator';
import { ASSISTANT_TYPING_LABEL } from '@/service/MessageService.label';
import { render, screen } from '@testing-library/react';
import { expect, it } from 'vitest';

it('Affiche un statut accessible avec le libellé reçu', () => {
  render(<TypingIndicator label={ASSISTANT_TYPING_LABEL} />);
  expect(screen.getByRole('status', { name: ASSISTANT_TYPING_LABEL })).toBeInTheDocument();
});
