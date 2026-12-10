import { describe, expect, it } from 'vitest';
import { displayMessages, getToolMessageLabel, isKnownTool } from '@/service/MessageService';
import { UNKNOWN_TOOL_MESSAGE_LABEL } from '@/service/MessageService.label';
import { assistantMessage, toolMessage, userMessage } from '@/test/fixture/message';
import type { MessageT } from '@/types/chat';

const ids = (messages: MessageT[]) => messages.map((message) => message.id);

describe('displayMessages', () => {
  it('renvoie une liste vide pour une liste vide', () => {
    expect(displayMessages([])).toEqual([]);
  });

  it('affiche tout pour un tour sans outil', () => {
    expect(ids(displayMessages([userMessage('u1'), assistantMessage('a1')]))).toEqual(['u1', 'a1']);
  });

  it('affiche le texte arrivé après un outil tant qu’aucun autre outil ne le suit', () => {
    expect(
      ids(displayMessages([userMessage('u1'), toolMessage('t1'), assistantMessage('a1')])),
    ).toEqual(['u1', 't1', 'a1']);
  });

  it('masque un texte suivi d’un appel d’outil', () => {
    expect(
      ids(displayMessages([userMessage('u1'), assistantMessage('a1'), toolMessage('t1')])),
    ).toEqual(['u1', 't1']);
  });

  it('affiche le texte final après les outils et masque les textes intermédiaires', () => {
    const messages = [
      userMessage('u1'),
      assistantMessage('a1'),
      toolMessage('t1'),
      assistantMessage('a2'),
      toolMessage('t2'),
      assistantMessage('a3'),
    ];
    expect(ids(displayMessages(messages))).toEqual(['u1', 't1', 't2', 'a3']);
  });

  it('n’affiche aucun texte quand le tour se termine sur un outil', () => {
    const messages = [
      userMessage('u1'),
      assistantMessage('a1'),
      toolMessage('t1'),
      toolMessage('t2'),
    ];
    expect(ids(displayMessages(messages))).toEqual(['u1', 't1', 't2']);
  });

  it('traite chaque tour indépendamment', () => {
    const messages = [
      userMessage('u1'),
      assistantMessage('a1'),
      toolMessage('t1'),
      assistantMessage('a2'),
      userMessage('u2'),
      assistantMessage('a3'),
      userMessage('u3'),
      assistantMessage('a4'),
      toolMessage('t2'),
    ];
    expect(ids(displayMessages(messages))).toEqual(['u1', 't1', 'a2', 'u2', 'a3', 'u3', 't2']);
  });

  it('masque un texte final vide de l’assistant', () => {
    expect(ids(displayMessages([userMessage('u1'), assistantMessage('a1', '')]))).toEqual(['u1']);
  });

  it('masque un texte vide de l’assistant arrivé après un outil', () => {
    expect(
      ids(displayMessages([userMessage('u1'), toolMessage('t1'), assistantMessage('a1', '')])),
    ).toEqual(['u1', 't1']);
  });

  it('masque un message utilisateur vide', () => {
    expect(ids(displayMessages([userMessage('u1', ''), assistantMessage('a1')]))).toEqual(['a1']);
  });

  it('masque les textes vides dans chaque tour', () => {
    const messages = [
      userMessage('u1'),
      assistantMessage('a1', ''),
      userMessage('u2'),
      toolMessage('t1'),
      assistantMessage('a2', ''),
      userMessage('u3'),
      assistantMessage('a3'),
    ];
    expect(ids(displayMessages(messages))).toEqual(['u1', 'u2', 't1', 'u3', 'a3']);
  });

  it('ne modifie pas la liste reçue', () => {
    const messages = [userMessage('u1'), assistantMessage('a1'), toolMessage('t1')];
    const copy = structuredClone(messages);
    displayMessages(messages);
    expect(messages).toEqual(copy);
  });
});

describe('getToolMessageLabel', () => {
  it('renvoie les libellés de extract_job_posting', () => {
    expect(getToolMessageLabel('extract_job_posting')).toEqual({
      running: "En train d'extraire l'annonce",
      done: "Extraction de l'annonce",
    });
  });

  it('renvoie le libellé générique pour un outil inconnu', () => {
    expect(getToolMessageLabel('search_company')).toEqual(UNKNOWN_TOOL_MESSAGE_LABEL);
  });
});

describe('isKnownTool', () => {
  it('reconnaît extract_job_posting', () => {
    expect(isKnownTool('extract_job_posting')).toBe(true);
  });

  it('ne reconnaît pas un outil absent de la table', () => {
    expect(isKnownTool('search_company')).toBe(false);
  });
});
