import type { ToolName } from '@/contract/events';
import type { ToolCallStatusEnum } from '@/enums/ToolCallStatusEnum';

export const TOOL_CALL_STATUS_LABELS: Record<ToolCallStatusEnum, string> = {
  pending: 'en cours',
  succeeded: 'succès',
  failed: 'erreur',
  interrupted: 'interrompu',
  no_content: 'aucun contenu',
};

export type ToolMessageLabelT = {
  running: string;
  done: string;
};

export const UNKNOWN_TOOL_MESSAGE_LABEL: ToolMessageLabelT = {
  running: "En train d'exécuter un outil",
  done: 'Outil',
};

export const TOOL_MESSAGE_LABELS: Record<ToolName, ToolMessageLabelT> = {
  extract_job_posting: {
    running: "En train d'extraire l'annonce",
    done: "Extraction de l'annonce",
  },
};
