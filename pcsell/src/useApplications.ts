import { useCallback, useEffect, useState } from "react";
import { api } from "./api";
import type { Application } from "./model";

export function useApplications() {
  const [list, setList] = useState<Application[] | null>(null);
  const [error, setError] = useState("");
  const [turn, setTurn] = useState(0);

  useEffect(() => {
    let alive = true;
    api.applications()
      .then((r) => alive && (setList(r), setError("")))
      .catch((e: Error) => alive && setError(e.message));
    return () => { alive = false; };
  }, [turn]);

  const reload = useCallback(() => {
    setError("");
    setTurn((t) => t + 1);
  }, []);
  return { list, error, reload };
}
