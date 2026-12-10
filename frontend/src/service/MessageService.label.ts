import type { ToolResultStatusEnum } from '@/enums/ToolResultStatusEnum';

export const ASSISTANT_TYPING_LABEL = "L'assistant répond";

export const TOOL_RESULT_STATUS_LABELS: Record<ToolResultStatusEnum, string> = {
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

export const TOOL_MESSAGE_LABELS: Record<string, ToolMessageLabelT> = {
  extract_job_posting: {
    running: "En train d'extraire l'annonce",
    done: "Extraction de l'annonce",
  },
};
