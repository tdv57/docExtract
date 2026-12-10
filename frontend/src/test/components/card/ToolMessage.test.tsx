import { ToolMessage } from '@/components/card/ToolMessage';
import { ToolResultStatusEnumValue } from '@/enums/ToolResultStatusEnum';
import { makeJobPostingReply } from '@/test/fixture/tools/jobPosting';
import { toolMessage } from '@/test/fixture/message';
import { render, screen } from '@testing-library/react';
import { afterEach, expect, it, vi } from 'vitest';

afterEach(() => {
  vi.restoreAllMocks();
});

it("Affiche le nom de l'outil, le badge en cours et l'indicateur quand l'outil n'a pas de résultat", () => {
  render(<ToolMessage message={toolMessage('call_1').message} />);
  expect(screen.getByText("Extraction de l'annonce")).toBeInTheDocument();
  expect(screen.getByText('en cours')).toHaveAttribute('data-variant', 'neutral');
  expect(screen.getByRole('status', { name: "En train d'extraire l'annonce" })).toBeInTheDocument();
});

it("Affiche le libellé générique quand l'outil est inconnu", () => {
  vi.spyOn(console, 'debug').mockImplementation(() => {});
  render(<ToolMessage message={toolMessage('call_1', 'search_company').message} />);
  expect(screen.getByText('Outil')).toBeInTheDocument();
  expect(screen.getByRole('status', { name: "En train d'exécuter un outil" })).toBeInTheDocument();
});

it("Affiche le succès et la carte de l'annonce sans indicateur", () => {
  render(
    <ToolMessage
      message={
        toolMessage('call_1', 'extract_job_posting', {
          status: ToolResultStatusEnumValue.SUCCEEDED,
          toolReply: makeJobPostingReply(),
        }).message
      }
    />,
  );
  expect(screen.getByText("Extraction de l'annonce")).toBeInTheDocument();
  expect(screen.getByText('succès')).toHaveAttribute('data-variant', 'success');
  expect(screen.getByRole('heading', { name: 'Développeur Full Stack' })).toBeInTheDocument();
  expect(screen.queryByText(/"title":/)).not.toBeInTheDocument();
  expect(screen.queryByRole('status')).not.toBeInTheDocument();
});

it.each([
  { status: ToolResultStatusEnumValue.FAILED, label: 'erreur' },
  { status: ToolResultStatusEnumValue.INTERRUPTED, label: 'interrompu' },
  { status: ToolResultStatusEnumValue.NO_CONTENT, label: 'aucun contenu' },
])('Affiche le badge $label et son message sans indicateur', ({ status, label }) => {
  render(
    <ToolMessage
      message={
        toolMessage('call_1', 'extract_job_posting', { status, message: 'Explication' }).message
      }
    />,
  );
  expect(screen.getByText("Extraction de l'annonce")).toBeInTheDocument();
  expect(screen.getByText(label)).toBeInTheDocument();
  expect(screen.getByText('Explication')).toBeInTheDocument();
  expect(screen.queryByRole('status')).not.toBeInTheDocument();
});

it('Ne log rien pour un outil connu', () => {
  const debug = vi.spyOn(console, 'debug').mockImplementation(() => {});
  render(<ToolMessage message={toolMessage('call_1').message} />);
  expect(debug).not.toHaveBeenCalled();
});

it("Log une seule fois le nom d'un outil inconnu, même quand son résultat arrive", () => {
  const debug = vi.spyOn(console, 'debug').mockImplementation(() => {});
  const { rerender } = render(
    <ToolMessage message={toolMessage('call_1', 'search_company').message} />,
  );
  rerender(
    <ToolMessage
      message={
        toolMessage('call_1', 'search_company', {
          status: ToolResultStatusEnumValue.INTERRUPTED,
          message: 'Appel interrompu',
        }).message
      }
    />,
  );
  expect(debug).toHaveBeenCalledTimes(1);
  expect(debug).toHaveBeenCalledWith(expect.stringContaining('search_company'));
});

it('Log une fois par appel quand plusieurs appels utilisent un outil inconnu', () => {
  const debug = vi.spyOn(console, 'debug').mockImplementation(() => {});
  render(
    <>
      <ToolMessage message={toolMessage('call_1', 'search_company').message} />
      <ToolMessage message={toolMessage('call_2', 'search_company').message} />
    </>,
  );
  expect(debug).toHaveBeenCalledTimes(2);
});
