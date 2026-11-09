import type { RoleEnum } from '../enums/RoleEnum';

export type TextDeltaT = {
  type: 'text_delta';
  text: string;
};

export type DoneT = {
  type: 'done';
};

export type ErrorT = {
  type: 'error';
  message: string;
};

export type ContextEventT = {
  type: 'context';
  message: string;
};

export type ChatEventDataT = TextDeltaT | DoneT | ErrorT | ContextEventT;

export type MessageT = {
  id: string;
  role: RoleEnum;
  content: string;
};
