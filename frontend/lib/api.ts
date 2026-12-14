"use client";

import { useEffect, useState } from "react";

const BASE = process.env.NEXT_PUBLIC_API_URL;
export const POLL_MS = 60_000;

/** Fetch a path now and every minute. Keeps the last good data if a poll fails. */
export function useApi<T>(path: string) {
  const [state, setState] = useState<{ data?: T; failed: boolean }>({ failed: false });

  useEffect(() => {
    let live = true;
    const load = async () => {
      try {
        const response = await fetch(`${BASE}${path}`);
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        const data = (await response.json()) as T;
        if (live) setState({ data, failed: false });
      } catch {
        if (live) setState((previous) => ({ ...previous, failed: true }));
      }
    };
    load();
    const timer = setInterval(load, POLL_MS);
    return () => {
      live = false;
      clearInterval(timer);
    };
  }, [path]);

  return { data: state.data, failed: state.failed, loading: !state.data && !state.failed };
}
