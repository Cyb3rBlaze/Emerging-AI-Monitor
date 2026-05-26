"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api";

export function EnrichButton({
  findingId,
  currentDocCount,
}: {
  findingId: string;
  currentDocCount: number;
}) {
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<string | null>(null);
  const router = useRouter();

  if (currentDocCount >= 10) {
    return (
      <span className="text-xs text-zinc-400">
        Max docs reached (10)
      </span>
    );
  }

  async function handleEnrich() {
    setLoading(true);
    setResult(null);
    try {
      const res = await api.enrichFinding(findingId);
      if (res.added === 0) {
        setResult("No new tweets found");
      } else {
        setResult(`+${res.added} docs (${res.total_docs} total)`);
      }
      router.refresh();
    } catch {
      setResult("Search failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <span className="flex items-center gap-2">
      <button
        onClick={handleEnrich}
        disabled={loading}
        className="rounded-md border border-zinc-300 px-3 py-1.5 text-sm font-medium text-zinc-700 hover:bg-zinc-100 disabled:opacity-50"
      >
        {loading ? "Searching X..." : "Find Related Tweets"}
      </button>
      {result && (
        <span className="text-xs text-zinc-500">{result}</span>
      )}
    </span>
  );
}
