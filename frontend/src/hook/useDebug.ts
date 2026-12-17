import { useEffect, useEffectEvent, useRef, useState } from 'react';
import { getChatDebug } from '@/api/Debug';
import type { LlmExchangeLog } from '@/contract/debug';

type DebugJournal = {
  conversationId: string;
  logs: LlmExchangeLog[];
  error?: string;
};

export function useDebug(conversationId: string, isStreaming: boolean) {
  const [isOpen, setIsOpen] = useState(false);
  const [journal, setJournal] = useState<DebugJournal | undefined>(undefined);
  const [isLoading, setIsLoading] = useState(false);
  const abortController = useRef<AbortController | undefined>(undefined);
  const wasStreaming = useRef(isStreaming);

  const current = journal?.conversationId === conversationId ? journal : undefined;

  const refresh = async () => {
    abortController.current?.abort();
    const controller = new AbortController();
    abortController.current = controller;
    setIsLoading(true);
    try {
      const logs = await getChatDebug(conversationId, controller.signal);
      if (controller.signal.aborted) return;
      setJournal({ conversationId, logs });
    } catch (e) {
      if (controller.signal.aborted) return;
      setJournal((previous) => ({
        conversationId,
        logs: previous?.conversationId === conversationId ? previous.logs : [],
        error: e instanceof Error ? e.message : 'Une erreur est survenue',
      }));
    } finally {
      if (abortController.current === controller) {
        abortController.current = undefined;
        setIsLoading(false);
      }
    }
  };

  const toggle = () => {
    if (!isOpen) void refresh();
    setIsOpen(!isOpen);
  };

  const onStreamEnded = useEffectEvent(() => {
    if (isOpen) void refresh();
  });

  useEffect(() => {
    if (wasStreaming.current && !isStreaming) onStreamEnded();
    wasStreaming.current = isStreaming;
  }, [isStreaming]);

  useEffect(() => () => abortController.current?.abort(), [conversationId]);

  return {
    isOpen,
    toggle,
    logs: current?.logs ?? [],
    error: current?.error,
    isLoading,
    refresh,
  };
}
