import type { ContractTypeEnum, SalaryPeriodEnum, WorkModeEnum } from '@/contract/events.generated';

export const NOT_SPECIFIED = 'non précisé';

export const NO_EXPERIENCE_REQUIRED = 'Premier emploi accepté';

export const FIRST_JOB_ONLY = 'Premier emploi uniquement';

export const JOB_POSTING_FIELD_LABELS = {
  company: 'Entreprise',
  location: 'Lieu',
  contract: 'Contrat',
  salary: 'Salaire',
  remote: 'Télétravail',
  experience: 'Expérience',
  stack: 'Stack',
} as const;

export const CONTRACT_TYPE_LABELS: Record<ContractTypeEnum, string> = {
  CDI: 'CDI',
  CDD: 'CDD',
  FREELANCE: 'Freelance',
  STAGE: 'Stage',
  ALTERNANCE: 'Alternance',
  AUTRE: 'Autre',
};

export const WORK_MODE_LABELS: Record<WorkModeEnum, string> = {
  ON_SITE: 'Sur site',
  REMOTE: 'Télétravail complet',
  HYBRID: 'Hybride',
};

export const SALARY_PERIOD_LABELS: Record<SalaryPeriodEnum, string> = {
  YEAR: 'an',
  MONTH: 'mois',
  DAY: 'jour',
  HOUR: 'heure',
};
