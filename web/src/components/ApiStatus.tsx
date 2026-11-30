"use client";
import { useEffect, useState } from "react";
import { getHealth, type Health } from "@/lib/api";

type State = { kind: "loading" } | { kind: "ok"; health: Health } | { kind: "unreachable" };

export default function ApiStatus() {
  const [state, setState] = useState<State>({ kind: "loading" });

  useEffect(() => {
    const controller = new AbortController();
    getHealth(controller.signal)
      .then(health => setState({ kind: "ok", health }))
      .catch(() => {
        if (!controller.signal.aborted) setState({ kind: "unreachable" });
      });
    return () => controller.abort();
  }, []);

  const label =
    state.kind === "loading" ? "Checking API…"
    : state.kind === "unreachable" ? "API unreachable"
    : `API ok · DB ${state.health.db}`;
  const healthy = state.kind === "ok" && state.health.db === "ok";

  return (
    <p role="status" className="text-center text-xs text-gray-500 mb-6">
      <span className={`inline-block w-2 h-2 rounded-full mr-2 ${healthy ? "bg-green-500" : state.kind === "loading" ? "bg-gray-300" : "bg-red-500"}`} />
      {label}
    </p>
  );
}
