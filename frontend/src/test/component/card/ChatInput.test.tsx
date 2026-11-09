import { expect, it, vi } from 'vitest';
import userEvent from '@testing-library/user-event';
import { render, screen } from '@testing-library/react';
import { ChatInput } from '@/component/card/ChatInput';

it('Doit envoyer et vider le message quand on appuie sur entrée', async () => {
  const user = userEvent.setup();
  const onSend = vi.fn();
  render(<ChatInput onSend={onSend} />);

  await user.type(screen.getByRole('textbox'), 'Salut{Enter}');

  expect(onSend).toHaveBeenCalledOnce();
  expect(onSend).toHaveBeenCalledWith('Salut');
  expect(screen.getByRole('textbox')).toHaveValue('');
});

it('Doit sauter une ligne quand on appuie sur shift + entrée', async () => {
  const user = userEvent.setup();
  const onSend = vi.fn();
  render(<ChatInput onSend={onSend} />);

  await user.type(screen.getByRole('textbox'), 'a{Shift>}{Enter}{/Shift}b');

  expect(onSend).toHaveBeenCalledTimes(0);
  expect(screen.getByRole('textbox')).toHaveValue('a\nb');
});

it('Ne doit pas appeler onSend si le champ est vide', async () => {
  const user = userEvent.setup();
  const onSend = vi.fn();
  render(<ChatInput onSend={onSend} />);

  await user.type(screen.getByRole('textbox'), '     {Enter}');
  expect(onSend).toHaveBeenCalledTimes(0);
  expect(screen.getByRole('textbox')).toHaveValue('     ');
});

it('Doit envoyer le message quand on appuie sur le bouton', async () => {
  const user = userEvent.setup();
  const onSend = vi.fn();

  render(<ChatInput onSend={onSend} />);

  await user.type(screen.getByRole('textbox'), 'Salut');
  await user.click(screen.getByRole('button'));

  expect(onSend).toHaveBeenCalledWith('Salut');
});

it('Ne Doit pas envoyer le message quand on est disabled', async () => {
  const user = userEvent.setup();
  const onSend = vi.fn();

  render(<ChatInput onSend={onSend} disabled={true} />);

  await user.type(screen.getByRole('textbox'), 'Salut{Enter}');
  await user.click(screen.getByRole('button'));

  expect(onSend).toHaveBeenCalledTimes(0);
});
