"use client";

import { useState } from "react";
import { api } from "@/lib/api";

export function MonitorButton({
  findingId,
  initialWatched,
}: {
  findingId: string;
  initialWatched: boolean;
}) {
  const [watched, setWatched] = useState(initialWatched);
  const [loading, setLoading] = useState(false);

  async function handleToggle() {
    setLoading(true);
    try {
      const res = await api.toggleWatch(findingId);
      setWatched(res.manually_watched);
    } finally {
      setLoading(false);
    }
  }

  return (
    <button
      onClick={handleToggle}
      disabled={loading}
      className={`rounded-md px-3 py-1.5 text-sm font-medium disabled:opacity-50 ${
        watched
          ? "bg-amber-100 text-amber-800 hover:bg-amber-200"
          : "border border-zinc-300 text-zinc-700 hover:bg-zinc-100"
      }`}
    >
      {loading ? "..." : watched ? "Watching" : "Add to Watchlist"}
    </button>
  );
}
