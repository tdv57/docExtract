import Ajv2020 from 'ajv/dist/2020';
import addFormats from 'ajv-formats';
import type * as Generated from './events.generated';
import schema from '../../../docs/chat_event_data.json';

export type * from './events.generated';

export type ToolIdentifier = Omit<Generated.ToolIdentifier, 'name'> & { name: string };

export type ToolCallEvent = Omit<Generated.ToolCallEvent, 'tool_calls'> & {
  tool_calls: [ToolIdentifier, ...ToolIdentifier[]];
};

export type ToolResultErrorEvent = Omit<Generated.ToolResultErrorEvent, 'tool_identifier'> & {
  tool_identifier: ToolIdentifier;
};

export type ToolResultSuccessEvent = Omit<Generated.ToolResultSuccessEvent, 'tool_identifier'> & {
  tool_identifier: ToolIdentifier;
};

export type ToolResultEvent = ToolResultErrorEvent | ToolResultSuccessEvent;

export type ChatEventData =
  | Generated.TextDelta
  | Generated.Done
  | Generated.Error
  | Generated.ContextEvent
  | ToolResultEvent
  | ToolCallEvent;

export type StreamEvent = ChatEventData;

const tolerantSchema = {
  ...schema,
  $defs: {
    ...schema.$defs,
    ToolIdentifier: {
      ...schema.$defs.ToolIdentifier,
      properties: {
        ...schema.$defs.ToolIdentifier.properties,
        name: { type: 'string', minLength: 1 },
      },
    },
  },
};

const ajv = new Ajv2020({ strict: false });
addFormats(ajv);
const isStreamEvent = ajv.compile<StreamEvent>(tolerantSchema);

export function parseStreamEvent(data: unknown): StreamEvent | undefined {
  if (!isStreamEvent(data)) {
    console.error(`Événement hors contrat : ${ajv.errorsText(isStreamEvent.errors)}`);
    return;
  }
  return data;
}
