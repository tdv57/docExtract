import { useEffect, useState } from 'react';

type FetchState<T> =
  { status: 'loading' } | { status: 'error'; message: string } | { status: 'success'; data: T };

export function useFetch<T>(load: (signal: AbortSignal) => Promise<T>): FetchState<T> {
  const [state, setState] = useState<FetchState<T>>({ status: 'loading' });

  useEffect(() => {
    const controller = new AbortController();
    load(controller.signal)
      .then((data) => setState({ status: 'success', data }))
      .catch((error: unknown) => {
        if (!controller.signal.aborted) {
          setState({ status: 'error', message: String(error) });
        }
      });
    return () => controller.abort();
  }, [load]);

  return state;
}
