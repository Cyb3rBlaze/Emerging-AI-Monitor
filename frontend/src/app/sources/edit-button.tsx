"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { api, type Source } from "@/lib/api";
import { ArxivFields, buildArxivConfig, parseArxivCategories } from "./arxiv-fields";

export function EditSourceButton({ source }: { source: Source }) {
  const [editing, setEditing] = useState(false);
  const [name, setName] = useState(source.name);
  const [username, setUsername] = useState(source.config.username || "");
  const [keywords, setKeywords] = useState(source.config.keywords || "");
  const [query, setQuery] = useState(source.config.query || "");
  const [arxivQueryMode, setArxivQueryMode] = useState(source.config.query_mode || "natural");
  const [arxivCategories, setArxivCategories] = useState(parseArxivCategories(source.config.categories));
  const [loading, setLoading] = useState(false);
  const router = useRouter();
  const isXAccount = source.source_type === "x_account";
  const isXSearch = source.source_type === "x_search";
  const isArxiv = source.source_type === "arxiv_query";

  async function handleSave() {
    setLoading(true);
    try {
      const config: Record<string, string> = {};
      if (isXAccount) {
        if (username.trim()) config.username = username.trim();
        if (keywords.trim()) config.keywords = keywords.trim();
      } else if (isXSearch) {
        if (query.trim()) {
          config.query = query.trim();
        }
      } else if (isArxiv) {
        Object.assign(
          config,
          buildArxivConfig({
            query,
            queryMode: arxivQueryMode,
            categories: arxivCategories,
          })
        );
      }
      await api.updateSource(source.id, { name, config });
      setEditing(false);
      router.refresh();
    } finally {
      setLoading(false);
    }
  }

  function handleCancel() {
    setEditing(false);
    setName(source.name);
    setUsername(source.config.username || "");
    setKeywords(source.config.keywords || "");
    setQuery(source.config.query || "");
    setArxivQueryMode(source.config.query_mode || "natural");
    setArxivCategories(parseArxivCategories(source.config.categories));
  }

  if (!editing) {
    return (
      <button
        onClick={() => setEditing(true)}
        className="rounded-md border border-zinc-200 bg-white px-2.5 py-1.5 text-xs font-medium text-zinc-700 hover:bg-zinc-50 hover:border-zinc-300"
      >
        Edit
      </button>
    );
  }

  return (
    <div className="flex items-center gap-2 flex-wrap">
      <input
        value={name}
        onChange={(e) => setName(e.target.value)}
        placeholder="Name"
        autoFocus
        className="rounded-md border border-zinc-300 px-2.5 py-1.5 text-xs w-24 focus:outline-none focus:ring-2 focus:ring-blue-100 focus:border-blue-400"
      />
      {isXAccount && (
        <>
          <input
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            placeholder="Username"
            className="rounded-md border border-zinc-300 px-2.5 py-1.5 text-xs w-24 focus:outline-none focus:ring-2 focus:ring-blue-100 focus:border-blue-400"
          />
          <input
            value={keywords}
            onChange={(e) => setKeywords(e.target.value)}
            placeholder="Keywords"
            className="rounded-md border border-zinc-300 px-2.5 py-1.5 text-xs w-32 focus:outline-none focus:ring-2 focus:ring-blue-100 focus:border-blue-400"
          />
        </>
      )}
      {(isXSearch || isArxiv) && (
        isArxiv ? (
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
        ) : (
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search query"
            className="rounded-md border border-zinc-300 px-2.5 py-1.5 text-xs w-56 focus:outline-none focus:ring-2 focus:ring-blue-100 focus:border-blue-400"
          />
        )
      )}
      <button
        onClick={handleSave}
        disabled={
          loading ||
          (isXAccount && !username.trim()) ||
          ((isXSearch || isArxiv) && !query.trim())
        }
        className="rounded-md bg-blue-600 px-2.5 py-1.5 text-xs font-medium text-white hover:bg-blue-700 disabled:opacity-50"
      >
        {loading ? "Saving..." : "Save"}
      </button>
      <button
        onClick={handleCancel}
        className="rounded-md border border-zinc-200 px-2.5 py-1.5 text-xs text-zinc-500 hover:bg-zinc-50"
      >
        Cancel
      </button>
    </div>
  );
}
