import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { expect, it, vi } from 'vitest';
import { DebugPanel } from '@/components/debug/DebugPanel';
import type { LlmExchangeLog } from '@/contract/debug';
import { makeLog } from '@/test/fixture/debug';

const renderPanel = (
  props: Partial<{
    isOpen: boolean;
    logs: LlmExchangeLog[];
    error: string;
    isLoading: boolean;
    onRefresh: () => void;
  }> = {},
) =>
  render(
    <DebugPanel
      isOpen={props.isOpen ?? true}
      logs={props.logs ?? []}
      error={props.error}
      isLoading={props.isLoading ?? false}
      onRefresh={props.onRefresh ?? vi.fn()}
    />,
  );

it('Affiche le résumé de chaque échange', () => {
  renderPanel({
    logs: [
      makeLog('e1'),
      makeLog('e2', { agent: 'resume', system_prompt_name: 'resume_historique' }),
    ],
  });

  expect(screen.getByText('Assistant')).toBeInTheDocument();
  expect(screen.getByText('assistant_emploi')).toBeInTheDocument();
  expect(screen.getByText('Résumé')).toBeInTheDocument();
  expect(screen.getByText('resume_historique')).toBeInTheDocument();
});

it.each([
  { end_reason: 'completed', label: 'terminé', variant: 'success' },
  { end_reason: 'failed', label: 'échec', variant: 'danger' },
  { end_reason: 'interrupted', label: 'interrompu', variant: 'warning' },
] as const)(
  'Affiche « $label » avec le variant $variant pour la fin $end_reason',
  ({ end_reason, label, variant }) => {
    renderPanel({ logs: [makeLog('e1', { end_reason })] });

    expect(screen.getByText(label)).toHaveAttribute('data-variant', variant);
  },
);

it("Affiche la requête et la réponse en JSON dans le détail de l'échange", () => {
  renderPanel({
    logs: [makeLog('e1', { response: { text: 'Bonjour', tool_calls: [] } })],
  });

  expect(screen.getByText(/"text": "Bonjour"/)).toBeInTheDocument();
  expect(screen.getByText(/"model": "m"/)).toBeInTheDocument();
});

it("Indique qu'aucun échange n'est enregistré", () => {
  renderPanel();

  expect(screen.getByText('Aucun échange enregistré pour cette conversation.')).toBeInTheDocument();
});

it("Affiche l'erreur sans masquer les échanges déjà chargés", () => {
  renderPanel({ logs: [makeLog('e1')], error: 'Panne' });

  expect(screen.getByRole('alert')).toHaveTextContent('Panne');
  expect(screen.getByText('Assistant')).toBeInTheDocument();
});

it('Rafraîchit au clic sur le bouton', async () => {
  const onRefresh = vi.fn();
  renderPanel({ onRefresh });

  await userEvent.click(screen.getByRole('button', { name: 'Rafraîchir' }));

  expect(onRefresh).toHaveBeenCalledTimes(1);
});

it('Désactive le bouton pendant un chargement', () => {
  renderPanel({ isLoading: true });

  expect(screen.getByRole('button', { name: 'Rafraîchir' })).toBeDisabled();
});

it('Rend le panneau fermé inaccessible', () => {
  renderPanel({ isOpen: false });

  expect(screen.queryByRole('complementary')).not.toBeInTheDocument();
  expect(screen.getByRole('complementary', { hidden: true })).toHaveAttribute('inert');
});
