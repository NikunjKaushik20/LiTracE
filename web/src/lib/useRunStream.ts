"use client";

import { useEffect, useRef, useState } from "react";
import { streamUrl } from "./api";
import type { PipelineRun, ProgressEvent, StreamEvent } from "./types";

export interface RunStreamState {
  events: ProgressEvent[];
  result: PipelineRun | null;
  error: string | null;
  finished: boolean;
}

export function useRunStream(jobId: string | null): RunStreamState {
  const [state, setState] = useState<RunStreamState>({
    events: [],
    result: null,
    error: null,
    finished: false,
  });
  const sourceRef = useRef<EventSource | null>(null);

  useEffect(() => {
    if (!jobId) return;
    setState({ events: [], result: null, error: null, finished: false });

    const source = new EventSource(streamUrl(jobId));
    sourceRef.current = source;

    source.onmessage = (e) => {
      const event: StreamEvent = JSON.parse(e.data);
      if (event.type === "progress") {
        setState((s) => ({ ...s, events: [...s.events, event] }));
      } else if (event.type === "done") {
        setState((s) => ({ ...s, result: event.data, finished: true }));
        source.close();
      } else if (event.type === "error") {
        setState((s) => ({ ...s, error: event.message, finished: true }));
        source.close();
      }
    };

    source.onerror = () => {
      // Stream ended (server closed it after the sentinel) — not necessarily a failure.
      source.close();
    };

    return () => source.close();
  }, [jobId]);

  return state;
}
