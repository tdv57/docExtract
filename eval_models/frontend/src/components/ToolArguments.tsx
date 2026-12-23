import { Badge } from '@/components/ui/badge';

export function ToolArguments({ json }: { json: string }) {
  const value = parseJson(json);
  if (value === undefined) {
    return <p className="font-mono text-xs whitespace-pre-wrap wrap-anywhere">{json}</p>;
  }
  return <JsonValue value={value} />;
}

function JsonValue({ value }: { value: unknown }) {
  if (value === null || value === '') {
    return <span className="text-muted-foreground italic">non renseigné</span>;
  }
  if (Array.isArray(value)) return <JsonList items={value} />;
  if (typeof value === 'object') {
    return (
      <dl className="flex flex-col gap-2 text-sm">
        {Object.entries(value).map(([key, child]) => (
          <div key={key} className="grid grid-cols-[10rem_minmax(0,1fr)] gap-3">
            <dt className="font-mono text-xs leading-5 wrap-anywhere text-muted-foreground">
              {key}
            </dt>
            <dd className="wrap-anywhere">
              <JsonValue value={child} />
            </dd>
          </div>
        ))}
      </dl>
    );
  }
  return <span>{String(value)}</span>;
}

function JsonList({ items }: { items: unknown[] }) {
  if (items.length === 0) {
    return <span className="text-muted-foreground italic">liste vide</span>;
  }
  return (
    <ul className="flex flex-wrap gap-1">
      {items.map((item, index) => (
        <li key={index} className="max-w-full">
          {typeof item === 'object' ? (
            <JsonValue value={item} />
          ) : (
            <Badge variant="outline" className="h-auto bg-card whitespace-normal">
              {String(item)}
            </Badge>
          )}
        </li>
      ))}
    </ul>
  );
}

function parseJson(json: string): unknown {
  try {
    return JSON.parse(json);
  } catch {
    return undefined;
  }
}
