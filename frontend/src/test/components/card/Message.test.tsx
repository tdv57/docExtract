import { Message } from '@/components/card/Message';
import { ToolResultStatusEnumValue } from '@/enums/ToolResultStatusEnum';
import { assistantMessage, toolMessage, userMessage } from '@/test/fixture/message';
import { render, screen } from '@testing-library/react';
import { expect, it } from 'vitest';

it('Affiche le texte du message utilisateur', () => {
  render(<Message message={userMessage('u1', 'Analyse cette annonce')} />);
  expect(screen.getByText('Analyse cette annonce')).toBeInTheDocument();
});

it("Affiche le texte de l'assistant en Markdown", () => {
  render(<Message message={assistantMessage('a1', 'Voici le **résumé**')} />);
  expect(screen.getByText('résumé').tagName).toBe('STRONG');
});

it("Affiche un message d'outil avec son libellé", () => {
  render(<Message message={toolMessage('t1')} />);
  expect(screen.getByText("En train d'extraire l'annonce")).toBeInTheDocument();
});

it("Affiche le résultat d'un message d'outil", () => {
  render(
    <Message
      message={toolMessage('t1', 'extract_job_posting', {
        status: ToolResultStatusEnumValue.INTERRUPTED,
        message: 'Appel interrompu',
      })}
    />,
  );
  expect(screen.getByText("Extraction de l'annonce : interrompu")).toBeInTheDocument();
});
