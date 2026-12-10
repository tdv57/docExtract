import { MessageList } from '@/components/card/MessageList';
import { ToolResultStatusEnumValue } from '@/enums/ToolResultStatusEnum';
import { ASSISTANT_TYPING_LABEL } from '@/service/MessageService';
import { assistantMessage, toolMessage, userMessage } from '@/test/fixture/message';
import { makeJobPostingReply } from '@/test/fixture/tools/jobPosting';
import { render, screen } from '@testing-library/react';
import { beforeEach, expect, it, vi } from 'vitest';

const scrollIntoView = vi.fn();

beforeEach(() => {
  scrollIntoView.mockReset();
  Element.prototype.scrollIntoView = scrollIntoView;
});

it('Affiche les messages', () => {
  render(
    <MessageList
      messages={[userMessage('user-test', 'Salut'), assistantMessage('assistant-test', 'Bonjour')]}
      isStreaming={false}
    />,
  );
  expect(screen.getByText('Salut')).toBeInTheDocument();
  expect(screen.getByText('Bonjour')).toBeInTheDocument();
});

it.each([
  {
    name: 'le premier événement n’est pas encore arrivé',
    messages: [userMessage('u1')],
  },
  {
    name: 'un outil attend son résultat',
    messages: [userMessage('u1'), toolMessage('t1')],
  },
  {
    name: 'un outil a reçu son résultat et la suite n’est pas arrivée',
    messages: [
      userMessage('u1'),
      toolMessage('t1', 'extract_job_posting', {
        status: ToolResultStatusEnumValue.FAILED,
        message: 'Erreur',
      }),
    ],
  },
])("Affiche l'indicateur de l'assistant pendant le flux quand $name", ({ messages }) => {
  render(<MessageList messages={messages} isStreaming={true} />);
  expect(screen.getByRole('status', { name: ASSISTANT_TYPING_LABEL })).toBeInTheDocument();
});

it.each([
  {
    name: 'le texte de l’assistant arrive',
    isStreaming: true,
    messages: [userMessage('u1'), assistantMessage('a1', 'Bonjour')],
  },
  {
    name: 'le flux est terminé',
    isStreaming: false,
    messages: [userMessage('u1')],
  },
  {
    name: 'il n’y a aucun message',
    isStreaming: true,
    messages: [],
  },
])("N'affiche pas l'indicateur de l'assistant quand $name", ({ isStreaming, messages }) => {
  render(<MessageList messages={messages} isStreaming={isStreaming} />);
  expect(screen.queryByRole('status', { name: ASSISTANT_TYPING_LABEL })).not.toBeInTheDocument();
});

it("N'affiche pas les messages de l'assistant vides", () => {
  render(
    <MessageList
      messages={[
        userMessage('user-test', 'Salut'),
        assistantMessage('assistant-test', ''),
        userMessage('user-test2', 'Salut'),
        assistantMessage('assistant-test2', ''),
      ]}
      isStreaming={false}
    />,
  );
  expect(screen.queryByTestId('assistant-test')).not.toBeInTheDocument();
  expect(screen.queryByTestId('assistant-test2')).not.toBeInTheDocument();
  expect(screen.getByTestId('user-test')).toBeInTheDocument();
  expect(screen.getByTestId('user-test2')).toBeInTheDocument();
});

it('Masque les textes intermédiaires et affiche les outils puis le texte final', () => {
  render(
    <MessageList
      messages={[
        userMessage('u1', 'Analyse cette annonce'),
        assistantMessage('a1', "Je vais extraire l'annonce"),
        toolMessage('t1', 'extract_job_posting', {
          status: ToolResultStatusEnumValue.FAILED,
          message: 'Erreur',
        }),
        assistantMessage('a2', 'Voici le résumé'),
      ]}
      isStreaming={false}
    />,
  );
  expect(screen.getByText('Analyse cette annonce')).toBeInTheDocument();
  expect(screen.queryByText("Je vais extraire l'annonce")).not.toBeInTheDocument();
  expect(screen.getByText('erreur')).toBeInTheDocument();
  expect(screen.getByText('Voici le résumé')).toBeInTheDocument();
});

it("Affiche le texte, l'outil, sa carte puis le texte final dans l'ordre d'arrivée", () => {
  render(
    <MessageList
      messages={[
        userMessage('u1', 'Analyse cette annonce'),
        toolMessage('t1', 'extract_job_posting', {
          status: ToolResultStatusEnumValue.SUCCEEDED,
          toolReply: makeJobPostingReply(),
        }),
        assistantMessage('a1', 'Voici le résumé'),
      ]}
      isStreaming={false}
    />,
  );
  const ordered = [
    screen.getByText('Analyse cette annonce'),
    screen.getByText("Extraction de l'annonce"),
    screen.getByText('succès'),
    screen.getByRole('heading', { name: 'Développeur Full Stack' }),
    screen.getByText('Voici le résumé'),
  ];
  ordered.slice(1).forEach((element, index) => {
    expect(ordered[index].compareDocumentPosition(element)).toBe(Node.DOCUMENT_POSITION_FOLLOWING);
  });
});

it('Fait défiler vers le bas quand les messages changent', () => {
  const messages = [userMessage('user-test', 'Salut')];
  const { rerender } = render(<MessageList messages={messages} isStreaming={false} />);
  expect(scrollIntoView).toHaveBeenCalledTimes(1);
  rerender(<MessageList messages={messages} isStreaming={false} />);
  expect(scrollIntoView).toHaveBeenCalledTimes(1);
  rerender(
    <MessageList
      messages={[userMessage('user-test', 'Salut'), assistantMessage('assistant-test', 'Bonjour')]}
      isStreaming={false}
    />,
  );
  expect(scrollIntoView).toHaveBeenCalledTimes(2);
});
