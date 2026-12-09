import { ToolMessage } from '@/components/card/ToolMessage';
import { makeJobPostingReply } from '@/test/fixture/tools/jobPosting';
import { toolMessage } from '@/test/fixture/message';
import { render, screen } from '@testing-library/react';
import { afterEach, expect, it, vi } from 'vitest';

afterEach(() => {
  vi.restoreAllMocks();
});

it("Affiche le libellé en cours et l'indicateur quand l'outil n'a pas de résultat", () => {
  render(<ToolMessage message={toolMessage('call_1').message} />);
  expect(screen.getByText("En train d'extraire l'annonce")).toBeInTheDocument();
  expect(screen.getByRole('status')).toBeInTheDocument();
});

it("Affiche le libellé générique quand l'outil est inconnu", () => {
  vi.spyOn(console, 'debug').mockImplementation(() => {});
  render(<ToolMessage message={toolMessage('call_1', 'search_company').message} />);
  expect(screen.getByText("En train d'exécuter un outil")).toBeInTheDocument();
  expect(screen.getByRole('status')).toBeInTheDocument();
});

it("Affiche le succès et la carte de l'annonce sans indicateur", () => {
  render(
    <ToolMessage
      message={
        toolMessage('call_1', 'extract_job_posting', {
          success: true,
          toolReply: makeJobPostingReply(),
        }).message
      }
    />,
  );
  expect(screen.getByText("Extraction de l'annonce : succès")).toBeInTheDocument();
  expect(screen.getByRole('heading', { name: 'Développeur Full Stack' })).toBeInTheDocument();
  expect(screen.queryByText(/"title":/)).not.toBeInTheDocument();
  expect(screen.queryByRole('status')).not.toBeInTheDocument();
});

it("Affiche l'erreur et son message sans indicateur", () => {
  render(
    <ToolMessage
      message={
        toolMessage('call_1', 'extract_job_posting', {
          success: false,
          message: 'Appel interrompu',
        }).message
      }
    />,
  );
  expect(screen.getByText("Extraction de l'annonce : erreur")).toBeInTheDocument();
  expect(screen.getByText('Appel interrompu')).toBeInTheDocument();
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
        toolMessage('call_1', 'search_company', { success: false, message: 'Appel interrompu' })
          .message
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
