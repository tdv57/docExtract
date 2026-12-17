import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { getChatDebug } from '@/api/Debug';
import { Chat } from '@/components/hero/Chat';
import { makeLog } from '@/test/fixture/debug';

vi.mock('@/api/Debug', () => ({
  getChatDebug: vi.fn(),
}));
const mockedGetChatDebug = vi.mocked(getChatDebug);

beforeEach(() => {
  Element.prototype.scrollIntoView = vi.fn();
  mockedGetChatDebug.mockReset();
  mockedGetChatDebug.mockResolvedValue([makeLog('e1')]);
});

afterEach(() => {
  vi.unstubAllEnvs();
});

it("N'affiche ni le bouton ni le panneau debug quand le debug est désactivé", () => {
  vi.stubEnv('VITE_DEBUG_ENABLED', 'false');

  render(<Chat />);

  expect(screen.queryByRole('button', { name: 'Debug' })).not.toBeInTheDocument();
  expect(screen.queryByRole('complementary', { hidden: true })).not.toBeInTheDocument();
});

it('Ouvre le panneau et charge le journal de la conversation au clic sur Debug', async () => {
  vi.stubEnv('VITE_DEBUG_ENABLED', 'true');
  render(<Chat />);

  await userEvent.click(screen.getByRole('button', { name: 'Debug' }));

  expect(screen.getByRole('button', { name: 'Debug' })).toHaveAttribute('aria-pressed', 'true');
  expect(mockedGetChatDebug).toHaveBeenCalledWith(expect.any(String), expect.any(AbortSignal));
  expect(await screen.findByText('assistant_emploi')).toBeInTheDocument();
});
