"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api";

export function FindingActions({
  findingId,
  currentStatus,
}: {
  findingId: string;
  currentStatus: string;
}) {
  const [loading, setLoading] = useState(false);
  const router = useRouter();

  async function updateStatus(status: string) {
    setLoading(true);
    try {
      await api.updateFindingStatus(findingId, status);
      router.refresh();
    } finally {
      setLoading(false);
    }
  }

  return (
    <span className="flex gap-2">
      {currentStatus !== "reviewed" ? (
        <button
          onClick={() => updateStatus("reviewed")}
          disabled={loading}
          className="rounded-md border border-green-200 bg-green-50 px-2.5 py-1.5 text-xs font-medium text-green-700 hover:bg-green-100 hover:border-green-300 disabled:opacity-50"
        >
          {loading ? "..." : "Mark Reviewed"}
        </button>
      ) : (
        <button
          onClick={() => updateStatus("new")}
          disabled={loading}
          className="rounded-md border border-blue-200 bg-blue-50 px-2.5 py-1.5 text-xs font-medium text-blue-700 hover:bg-blue-100 hover:border-blue-300 disabled:opacity-50"
        >
          {loading ? "..." : "Mark Unreviewed"}
        </button>
      )}
      {currentStatus !== "dismissed" && (
        <button
          onClick={() => updateStatus("dismissed")}
          disabled={loading}
          className="rounded-md border border-zinc-200 bg-white px-2.5 py-1.5 text-xs font-medium text-zinc-500 hover:bg-zinc-50 hover:border-zinc-300 disabled:opacity-50"
        >
          {loading ? "..." : "Dismiss"}
        </button>
      )}
    </span>
  );
}
