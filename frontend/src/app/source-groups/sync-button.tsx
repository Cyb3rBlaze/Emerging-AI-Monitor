"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api";

export function SyncGroupButton({ groupId }: { groupId: string }) {
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<string | null>(null);
  const router = useRouter();

  async function handleSync() {
    setLoading(true);
    setResult(null);
    try {
      const res = await api.syncSourceGroup(groupId);
      setResult(`${res.new_raw_items} items, ${res.new_documents} docs`);
      router.refresh();
    } catch {
      setResult("Failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <span className="flex items-center gap-2">
      <button
        onClick={handleSync}
        disabled={loading}
        className="rounded-md border border-blue-200 bg-blue-50 px-2.5 py-1.5 text-xs font-medium text-blue-700 hover:bg-blue-100 hover:border-blue-300 disabled:opacity-50"
      >
        {loading ? "Syncing..." : "Sync All"}
      </button>
      {result && (
        <span className={`text-xs ${result === "Failed" ? "text-red-500" : "text-zinc-500"}`}>
          {result}
        </span>
      )}
    </span>
  );
}
