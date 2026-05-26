"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { api, type SourceGroup } from "@/lib/api";
import { ArxivFields, buildArxivConfig } from "./arxiv-fields";

export function CreateSourceForm({ groups }: { groups: SourceGroup[] }) {
  const [open, setOpen] = useState(false);
  const [name, setName] = useState("");
  const [groupId, setGroupId] = useState(groups[0]?.id || "");
  const [sourceType, setSourceType] = useState("x_account");
  const [username, setUsername] = useState("");
  const [keywords, setKeywords] = useState("");
  const [query, setQuery] = useState("");
  const [arxivQueryMode, setArxivQueryMode] = useState("natural");
  const [arxivCategories, setArxivCategories] = useState<string[]>([]);
  const [loading, setLoading] = useState(false);
  const router = useRouter();

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    const trimmedUsername = username.trim();
    const trimmedKeywords = keywords.trim();
    const trimmedQuery = query.trim();
    if (
      (sourceType === "x_account" && !trimmedUsername) ||
      (sourceType === "x_search" && !trimmedQuery) ||
      (sourceType === "arxiv_query" && !trimmedQuery)
    ) {
      return;
    }

    setLoading(true);
    try {
      const config: Record<string, string> = {};
      let fallbackName = "";

      if (sourceType === "x_account") {
        config.username = trimmedUsername;
        if (trimmedKeywords) config.keywords = trimmedKeywords;
        fallbackName = `@${trimmedUsername}`;
      } else if (sourceType === "x_search") {
        config.query = trimmedQuery;
        fallbackName = trimmedQuery;
      } else if (sourceType === "arxiv_query") {
        Object.assign(
          config,
          buildArxivConfig({
            query: trimmedQuery,
            queryMode: arxivQueryMode,
            categories: arxivCategories,
          })
        );
        fallbackName = `arXiv: ${trimmedQuery}`;
      }

      await api.createSource({
        source_group_id: groupId,
        name: name || fallbackName,
        source_type: sourceType,
        config,
      });
      setName("");
      setUsername("");
      setKeywords("");
      setQuery("");
      setArxivQueryMode("natural");
      setArxivCategories([]);
      setSourceType("x_account");
      setOpen(false);
      router.refresh();
    } finally {
      setLoading(false);
    }
  }

  if (!open) {
    return (
      <button
        onClick={() => setOpen(true)}
        className="rounded-md bg-zinc-900 px-3 py-1.5 text-sm font-medium text-white hover:bg-zinc-700"
      >
        Add Source
      </button>
    );
  }

  return (
    <form onSubmit={handleSubmit} className="flex items-end gap-2 flex-wrap">
      <select
        value={groupId}
        onChange={(e) => setGroupId(e.target.value)}
        className="rounded border border-zinc-300 px-2 py-1.5 text-sm"
      >
        {groups.map((g) => (
          <option key={g.id} value={g.id}>{g.name}</option>
        ))}
      </select>
      <select
        value={sourceType}
        onChange={(e) => setSourceType(e.target.value)}
        className="rounded border border-zinc-300 px-2 py-1.5 text-sm"
      >
        <option value="x_account">X account</option>
        <option value="x_search">X search</option>
        <option value="arxiv_query">arXiv query</option>
      </select>
      <input
        value={name}
        onChange={(e) => setName(e.target.value)}
        placeholder="Display name (optional)"
        className="rounded border border-zinc-300 px-2 py-1.5 text-sm"
      />
      {sourceType === "x_account" && (
        <>
          <input
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            placeholder="Username"
            className="rounded border border-zinc-300 px-2 py-1.5 text-sm"
          />
          <input
            value={keywords}
            onChange={(e) => setKeywords(e.target.value)}
            placeholder="Keywords (optional)"
            className="rounded border border-zinc-300 px-2 py-1.5 text-sm"
          />
        </>
      )}
      {sourceType === "x_search" && (
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search query (e.g. frontier model OR AI breakthrough)"
          className="rounded border border-zinc-300 px-2 py-1.5 text-sm min-w-80"
        />
      )}
      {sourceType === "arxiv_query" && (
        <div className="flex flex-col gap-2">
          <ArxivFields
            query={query}
            setQuery={setQuery}
            queryMode={arxivQueryMode}
            setQueryMode={setArxivQueryMode}
            categories={arxivCategories}
            setCategories={setArxivCategories}
          />
        </div>
      )}
      <button
        type="submit"
        disabled={
          loading ||
          (sourceType === "x_account" && !username.trim()) ||
          ((sourceType === "x_search" || sourceType === "arxiv_query") && !query.trim())
        }
        className="rounded-md bg-zinc-900 px-3 py-1.5 text-sm font-medium text-white hover:bg-zinc-700 disabled:opacity-50"
      >
        {loading ? "Adding..." : "Add"}
      </button>
      <button
        type="button"
        onClick={() => {
          setOpen(false);
          setName("");
          setUsername("");
          setKeywords("");
          setQuery("");
          setArxivQueryMode("natural");
          setArxivCategories([]);
          setSourceType("x_account");
        }}
        className="rounded-md border border-zinc-300 px-3 py-1.5 text-sm text-zinc-700 hover:bg-zinc-100"
      >
        Cancel
      </button>
    </form>
  );
}
