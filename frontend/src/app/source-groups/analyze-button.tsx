"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api";

export function AnalyzeGroupButton({ groupId }: { groupId: string }) {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");
  const [ignoreHistory, setIgnoreHistory] = useState(false);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<string | null>(null);
  const router = useRouter();

  async function handleAnalyze() {
    setLoading(true);
    setResult(null);
    try {
      const res = await api.analyzeSourceGroup(groupId, {
        query: query || undefined,
        ignoreHistory,
      });
      if (res.documents_analyzed === 0) {
        setResult("No new documents");
      } else if (res.findings_created === 0) {
        setResult(`0 findings from ${res.documents_analyzed} docs`);
      } else {
        setResult(`${res.findings_created} findings from ${res.documents_analyzed} docs`);
      }
      setQuery("");
      setIgnoreHistory(false);
      setOpen(false);
      router.refresh();
    } catch {
      setResult("Failed");
    } finally {
      setLoading(false);
    }
  }

  if (!open) {
    return (
      <span className="flex items-center gap-2">
        <button
          onClick={() => setOpen(true)}
          className="rounded-md border border-purple-200 bg-purple-50 px-2.5 py-1.5 text-xs font-medium text-purple-700 hover:bg-purple-100 hover:border-purple-300"
        >
          Analyze
        </button>
        {result && (
          <span className={`text-xs ${result === "Failed" ? "text-red-500" : "text-zinc-500"}`}>
            {result}
          </span>
        )}
      </span>
    );
  }

  return (
    <div className="flex items-center gap-2 flex-wrap">
      <input
        value={query}
        onChange={(e) => setQuery(e.target.value)}
        placeholder="Focus query (optional)"
        autoFocus
        className="rounded-md border border-zinc-300 px-2.5 py-1.5 text-xs w-48 focus:outline-none focus:ring-2 focus:ring-purple-100 focus:border-purple-400"
        onKeyDown={(e) => e.key === "Enter" && handleAnalyze()}
      />
      <label className="flex items-center gap-1 text-xs text-zinc-600">
        <input
          type="checkbox"
          checked={ignoreHistory}
          onChange={(e) => setIgnoreHistory(e.target.checked)}
          className="h-3.5 w-3.5 rounded border-zinc-300"
        />
        Ignore history
      </label>
      <button
        onClick={handleAnalyze}
        disabled={loading}
        className="rounded-md bg-purple-600 px-2.5 py-1.5 text-xs font-medium text-white hover:bg-purple-700 disabled:opacity-50"
      >
        {loading ? "Analyzing..." : "Run"}
      </button>
      <button
        onClick={() => { setOpen(false); setQuery(""); setIgnoreHistory(false); }}
        className="rounded-md border border-zinc-200 px-2.5 py-1.5 text-xs text-zinc-500 hover:bg-zinc-50"
      >
        Cancel
      </button>
    </div>
  );
}
