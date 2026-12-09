type TypingIndicatorPropsT = {
  label: string;
};

export function TypingIndicator({ label }: TypingIndicatorPropsT) {
  return (
    <div role="status" aria-label={label} className="flex gap-1">
      <span className="size-2 animate-pulse rounded-full bg-muted-foreground" />
      <span className="size-2 animate-pulse rounded-full bg-muted-foreground [animation-delay:150ms]" />
      <span className="size-2 animate-pulse rounded-full bg-muted-foreground [animation-delay:300ms]" />
    </div>
  );
}
