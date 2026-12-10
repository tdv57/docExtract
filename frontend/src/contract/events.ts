import Ajv2020 from 'ajv/dist/2020';
import addFormats from 'ajv-formats';
import type { ChatEventData } from './events.generated';
import schema from '../../../docs/chat_event_data.json';

export type * from './events.generated';

export type StreamEvent = ChatEventData;
const ajv = new Ajv2020({ strict: false });
addFormats(ajv);
const isStreamEvent = ajv.compile<StreamEvent>(schema);

export function parseStreamEvent(data: unknown): StreamEvent | undefined {
  if (!isStreamEvent(data)) {
    console.error(`Événement hors contrat : ${ajv.errorsText(isStreamEvent.errors)}`);
    return;
  }
  return data;
}
