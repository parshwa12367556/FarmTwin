import { useCallback, useEffect, useRef, useState } from "react";

export type Loaders = Record<string, () => Promise<unknown>>;

/** Loads several independent backend endpoints; partial failures are reported, never fabricated. */
export function useModuleData<T extends Record<string, unknown>>(loaders: Loaders) {
  const loadersRef = useRef(loaders);
  loadersRef.current = loaders;
  const [data, setData] = useState<Partial<T>>({});
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [notice, setNotice] = useState("");
  const [loading, setLoading] = useState(true);

  const refresh = useCallback(async () => {
    setLoading(true);
    const entries = Object.entries(loadersRef.current);
    const results = await Promise.allSettled(entries.map(([, fn]) => fn()));
    const next: Record<string, unknown> = {};
    const errs: Record<string, string> = {};
    results.forEach((r, i) => {
      const key = entries[i][0];
      if (r.status === "fulfilled") next[key] = r.value;
      else if (r.reason) errs[key] = r.reason instanceof Error ? r.reason.message : "Request failed";
    });
    setData(next as Partial<T>);
    setErrors(errs);
    setLoading(false);
  }, []);

  useEffect(() => { void refresh(); }, [refresh]);

  const run = useCallback(async (fn: () => Promise<unknown>, success: string) => {
    setNotice("");
    try {
      const result = await fn();
      setNotice(success);
      await refresh();
      return result;
    } catch (err) {
      setNotice("");
      throw err;
    }
  }, [refresh]);

  const showError = useCallback((err: unknown) => {
    setNotice(err instanceof Error ? err.message : "Request failed");
  }, []);

  const clearNotice = useCallback(() => setNotice(""), []);

  return { data, errors, notice, loading, refresh, run, showError, clearNotice };
}
