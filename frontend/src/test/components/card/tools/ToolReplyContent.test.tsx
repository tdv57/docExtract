import { ToolReplyContent } from '@/components/card/tools/ToolReplyContent';
import type { ToolReply } from '@/contract/events';
import { makeJobPostingReply } from '@/test/fixture/tools/jobPosting';
import { render, screen } from '@testing-library/react';
import { afterEach, expect, it, vi } from 'vitest';

afterEach(() => {
  vi.restoreAllMocks();
});

it("Affiche la carte de l'annonce pour une réponse job_posting", () => {
  render(<ToolReplyContent toolReply={makeJobPostingReply()} />);
  expect(screen.getByRole('heading', { name: 'Développeur Full Stack' })).toBeInTheDocument();
});

it('Affiche le JSON brut et log une erreur pour un type de réponse inattendu', () => {
  const consoleError = vi.spyOn(console, 'error').mockImplementation(() => {});
  const unexpectedReply = { type: 'company', content: { name: 'Acme' } } as unknown as ToolReply;

  render(<ToolReplyContent toolReply={unexpectedReply} />);

  expect(screen.getByText(/"name": "Acme"/)).toBeInTheDocument();
  expect(consoleError).toHaveBeenCalledWith(expect.stringContaining('company'));
});

it('Ne log qu’une fois un type de réponse inattendu malgré plusieurs rendus', () => {
  const consoleError = vi.spyOn(console, 'error').mockImplementation(() => {});
  const unexpectedReply = { type: 'company', content: { name: 'Acme' } } as unknown as ToolReply;

  const { rerender } = render(<ToolReplyContent toolReply={unexpectedReply} />);
  rerender(<ToolReplyContent toolReply={{ ...unexpectedReply }} />);
  rerender(<ToolReplyContent toolReply={{ ...unexpectedReply }} />);

  expect(consoleError).toHaveBeenCalledTimes(1);
});
