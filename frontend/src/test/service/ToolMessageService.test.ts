import { describe, expect, expectTypeOf, it } from 'vitest';
import type { ToolName } from '@/contract/events';
import { getToolCallStatus, getToolMessageLabel, isKnownTool } from '@/service/ToolMessageService';
import {
  TOOL_MESSAGE_LABELS,
  UNKNOWN_TOOL_MESSAGE_LABEL,
  type ToolMessageLabelT,
} from '@/service/ToolMessageService.label';
import { ToolCallStatusEnumValue } from '@/enums/ToolCallStatusEnum';
import { ToolResultStatusEnumValue } from '@/enums/ToolResultStatusEnum';
import { makeJobPostingReply } from '@/test/fixture/tools/jobPosting';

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

describe('getToolCallStatus', () => {
  it('renvoie pending quand le résultat n’est pas arrivé', () => {
    expect(getToolCallStatus(undefined)).toBe(ToolCallStatusEnumValue.PENDING);
  });

  it('renvoie succeeded pour un résultat réussi', () => {
    expect(
      getToolCallStatus({
        status: ToolResultStatusEnumValue.SUCCEEDED,
        toolReply: makeJobPostingReply(),
      }),
    ).toBe(ToolCallStatusEnumValue.SUCCEEDED);
  });

  it.each([
    ToolResultStatusEnumValue.FAILED,
    ToolResultStatusEnumValue.INTERRUPTED,
    ToolResultStatusEnumValue.NO_CONTENT,
  ])('renvoie %s pour un résultat sans réponse de l’outil', (status) => {
    expect(getToolCallStatus({ status, message: 'Explication' })).toBe(status);
  });
});

describe('isKnownTool', () => {
  it('reconnaît extract_job_posting', () => {
    expect(isKnownTool('extract_job_posting')).toBe(true);
  });

  it('ne reconnaît pas un outil absent de la table', () => {
    expect(isKnownTool('search_company')).toBe(false);
  });

  it('réduit le nom au type ToolName quand l’outil est connu', () => {
    const toolName: string = 'extract_job_posting';
    if (isKnownTool(toolName)) expectTypeOf(toolName).toEqualTypeOf<ToolName>();
  });
});

describe('TOOL_MESSAGE_LABELS', () => {
  it('exige un libellé pour chaque nom d’outil du contrat', () => {
    expectTypeOf(TOOL_MESSAGE_LABELS).toEqualTypeOf<Record<ToolName, ToolMessageLabelT>>();
  });
});
