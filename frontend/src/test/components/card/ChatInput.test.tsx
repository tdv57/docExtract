import { beforeEach, expect, it, vi } from 'vitest';
import userEvent from '@testing-library/user-event';
import { render, screen } from '@testing-library/react';
import { ChatInput } from '@/components/card/ChatInput';
import { useState, type ComponentProps } from 'react';

type Props = Omit<ComponentProps<typeof ChatInput>, 'input' | 'setInput'>;

function ChatInputWrapper(props: Props) {
  const [input, setInput] = useState('');
  return <ChatInput {...props} input={input} setInput={setInput} />;
}

const onSend = vi.fn();
const onStop = vi.fn();
const isStreaming = false;

beforeEach(() => {
  vi.clearAllMocks();
});

it('Doit envoyer et vider le message quand on appuie sur entrée', async () => {
  const user = userEvent.setup();
  render(<ChatInputWrapper onStop={onStop} isStreaming={isStreaming} onSend={onSend} />);
  await user.type(screen.getByRole('textbox'), 'Salut{Enter}');
  expect(onSend).toHaveBeenCalledOnce();
  expect(onSend).toHaveBeenCalledWith('Salut');
  expect(screen.getByRole('textbox')).toHaveValue('');
});

it('Doit sauter une ligne quand on appuie sur shift + entrée', async () => {
  const user = userEvent.setup();
  render(<ChatInputWrapper onStop={onStop} isStreaming={isStreaming} onSend={onSend} />);
  await user.type(screen.getByRole('textbox'), 'a{Shift>}{Enter}{/Shift}b');
  expect(onSend).toHaveBeenCalledTimes(0);
  expect(screen.getByRole('textbox')).toHaveValue('a\nb');
});

it('Ne doit pas appeler onSend si le champ est vide', async () => {
  const user = userEvent.setup();
  render(<ChatInputWrapper onStop={onStop} isStreaming={isStreaming} onSend={onSend} />);
  await user.type(screen.getByRole('textbox'), '     {Enter}');
  expect(onSend).toHaveBeenCalledTimes(0);
  expect(screen.getByRole('textbox')).toHaveValue('     ');
});

it('Doit envoyer le message quand on appuie sur le bouton', async () => {
  const user = userEvent.setup();

  render(<ChatInputWrapper onStop={onStop} isStreaming={isStreaming} onSend={onSend} />);
  await user.type(screen.getByRole('textbox'), 'Salut');
  await user.click(screen.getByRole('button'));

  expect(onSend).toHaveBeenCalledWith('Salut');
});

it('Ne doit pas envoyer le message pendant le streaming', async () => {
  render(<ChatInputWrapper onStop={onStop} isStreaming={true} onSend={onSend} />);
  expect(screen.queryByRole('button', { name: 'Send' })).not.toBeInTheDocument();
});

it('Ne doit pas afficher le bouton Stop hors streaming', async () => {
  render(<ChatInputWrapper onStop={onStop} isStreaming={false} onSend={onSend} />);
  expect(screen.queryByRole('button', { name: 'Stop' })).not.toBeInTheDocument();
});

it('Doit afficher le bouton Stop pendant le streaming', async () => {
  render(<ChatInputWrapper onStop={onStop} isStreaming={true} onSend={onSend} />);
  expect(screen.getByRole('button', { name: 'Stop' })).toBeInTheDocument();
});

it('Doit appeler onStop au clic sur Stop', async () => {
  const user = userEvent.setup();

  render(<ChatInputWrapper onStop={onStop} isStreaming={true} onSend={onSend} />);
  await user.click(screen.getByRole('button', { name: 'Stop' }));
  expect(onStop).toHaveBeenCalledTimes(1);
});
