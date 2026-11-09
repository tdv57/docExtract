import { MessageList } from '@/component/card/MessageList';
import { RoleEnumValue } from '@/enums/RoleEnum';
import { render, screen } from '@testing-library/react';
import { beforeEach, expect, it, vi } from 'vitest';

const scrollIntoView = vi.fn();

beforeEach(() => {
  scrollIntoView.mockReset();
  Element.prototype.scrollIntoView = scrollIntoView;
});

const user = (id: string, content: string) => ({ id, content, role: RoleEnumValue.USER });
const assitant = (id: string, content: string) => ({ id, content, role: RoleEnumValue.ASSISTANT });

it('Affiche les messages', () => {
  render(
    <MessageList
      messages={[user('user-test', 'Salut'), assitant('assistant-test', 'Bonjour')]}
      isStreaming={false}
    />,
  );
  expect(screen.getByText('Salut')).toBeInTheDocument();
  expect(screen.getByText('Bonjour')).toBeInTheDocument();
});

it("Affiche l'indicateur de refléxion quand le nouveau message de l'assistant est vide et on est en train de stream", () => {
  render(
    <MessageList
      messages={[user('user-test', 'Salut'), assitant('assistant-test', '')]}
      isStreaming={true}
    />,
  );
  expect(screen.getByRole('status')).toBeInTheDocument();
});

it.each([
  {
    name: 'pas en streaming, même avec un assistant vide',
    isStreaming: false,
    messages: [user('user-test', 'Salut'), assitant('assistant-test', '')],
  },
  {
    name: "streaming, mais l'assistant a déjà du contenu",
    isStreaming: true,
    messages: [user('user-test', 'Salut'), assitant('assistant-test', 'Bonjour')],
  },
  {
    name: 'streaming, mais pas de message',
    isStreaming: true,
    messages: [],
  },
])("N'affiche pas l'indicateur de refléxion si $name", ({ isStreaming, messages }) => {
  render(<MessageList messages={messages} isStreaming={isStreaming} />);
  expect(screen.queryByRole('status')).not.toBeInTheDocument();
});

it("Ne doit pas affiché les bulles d'assistant", () => {
  render(
    <MessageList
      messages={[
        user('user-test', 'Salut'),
        assitant('assistant-test', ''),
        user('user-test2', 'Salut'),
        assitant('assistant-test2', ''),
      ]}
      isStreaming={false}
    />,
  );
  expect(screen.queryByTestId('assistant-test2')).not.toBeInTheDocument();
  expect(screen.queryByTestId('assistant-test')).not.toBeInTheDocument();
  expect(screen.queryByTestId('user-test2')).toBeInTheDocument();
  expect(screen.queryByTestId('user-test')).toBeInTheDocument();
});

it('Fait défiler vers le bas quand les messages changent', () => {
  const messages = [user('user-test', 'Salut')];
  const { rerender } = render(<MessageList messages={messages} isStreaming={false} />);
  expect(scrollIntoView).toHaveBeenCalledTimes(1);
  rerender(<MessageList messages={messages} isStreaming={false} />);
  expect(scrollIntoView).toHaveBeenCalledTimes(1);
  rerender(
    <MessageList
      messages={[user('user-test', 'Salut'), assitant('assistant-test', 'Bonjour')]}
      isStreaming={false}
    />,
  );
  expect(scrollIntoView).toHaveBeenCalledTimes(2);
});
