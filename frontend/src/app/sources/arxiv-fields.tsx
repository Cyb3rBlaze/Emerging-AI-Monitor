"use client";

import { useState } from "react";
import { api, type ArxivPreviewResponse } from "@/lib/api";

export const ARXIV_CATEGORY_OPTIONS = [
  { value: "cs.AI", label: "AI" },
  { value: "cs.LG", label: "ML" },
  { value: "cs.CL", label: "Language" },
  { value: "cs.RO", label: "Robotics" },
  { value: "stat.ML", label: "Stats ML" },
  { value: "cs.CV", label: "Vision" },
] as const;

const CATEGORY_PRESETS = [
  { label: "ML Core", categories: ["cs.LG", "stat.ML", "cs.AI"] },
  { label: "LLM/Agents", categories: ["cs.CL", "cs.AI", "cs.LG"] },
  { label: "Embodied", categories: ["cs.RO", "cs.AI", "cs.CV"] },
] as const;

export function buildArxivConfig({
  query,
  queryMode,
  categories,
}: {
  query: string;
  queryMode: string;
  categories: string[];
}) {
  const config: Record<string, string> = {
    query: query.trim(),
    query_mode: queryMode,
    monitor_sort_by: "submittedDate",
  };
  if (categories.length > 0) {
    config.categories = categories.join(",");
  }
  return config;
}

export function parseArxivCategories(value: string | undefined): string[] {
  if (!value) return [];
  return value.split(",").map((item) => item.trim()).filter(Boolean);
}

export function ArxivFields({
  query,
  setQuery,
  queryMode,
  setQueryMode,
  categories,
  setCategories,
}: {
  query: string;
  setQuery: (value: string) => void;
  queryMode: string;
  setQueryMode: (value: string) => void;
  categories: string[];
  setCategories: (value: string[]) => void;
}) {
  const [preview, setPreview] = useState<ArxivPreviewResponse | null>(null);
  const [previewLoading, setPreviewLoading] = useState(false);
  const [previewError, setPreviewError] = useState<string | null>(null);

  function toggleCategory(category: string) {
    setCategories(
      categories.includes(category)
        ? categories.filter((item) => item !== category)
        : [...categories, category]
    );
  }

  function applyPreset(presetCategories: readonly string[]) {
    setCategories([...presetCategories]);
  }

  async function handlePreview() {
    if (!query.trim()) return;
    setPreviewLoading(true);
    setPreviewError(null);
    try {
      const response = await api.previewArxivQuery({
        query: query.trim(),
        query_mode: queryMode,
        categories,
        limit: 5,
      });
      setPreview(response);
    } catch {
      setPreviewError("Preview failed");
    } finally {
      setPreviewLoading(false);
    }
  }

  return (
    <>
      <div className="flex items-center gap-2 flex-wrap">
        <select
          value={queryMode}
          onChange={(e) => setQueryMode(e.target.value)}
          className="rounded border border-zinc-300 px-2 py-1.5 text-sm"
        >
          <option value="natural">Natural language</option>
          <option value="manual">Advanced arXiv syntax</option>
        </select>
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder={
            queryMode === "manual"
              ? 'Advanced query (e.g. all:"reinforcement learning" AND cat:cs.LG)'
              : 'Topic (e.g. reinforcement learning)'
          }
          className="rounded border border-zinc-300 px-2 py-1.5 text-sm min-w-80"
        />
        <button
          type="button"
          onClick={handlePreview}
          disabled={previewLoading || !query.trim()}
          className="rounded-md border border-blue-200 bg-blue-50 px-3 py-1.5 text-sm font-medium text-blue-700 hover:bg-blue-100 disabled:opacity-50"
        >
          {previewLoading ? "Previewing..." : "Preview"}
        </button>
      </div>

      <div className="flex items-center gap-2 flex-wrap">
        <span className="text-xs font-medium uppercase tracking-wide text-zinc-500">Category presets</span>
        {CATEGORY_PRESETS.map((preset) => (
          <button
            key={preset.label}
            type="button"
            onClick={() => applyPreset(preset.categories)}
            className="rounded-full border border-zinc-300 px-2.5 py-1 text-xs text-zinc-700 hover:bg-zinc-100"
          >
            {preset.label}
          </button>
        ))}
        {categories.length > 0 && (
          <button
            type="button"
            onClick={() => setCategories([])}
            className="text-xs text-blue-600 hover:underline"
          >
            Clear
          </button>
        )}
      </div>

      <div className="flex items-center gap-2 flex-wrap">
        {ARXIV_CATEGORY_OPTIONS.map((option) => (
          <label
            key={option.value}
            className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-1 text-xs ${
              categories.includes(option.value)
                ? "border-blue-300 bg-blue-50 text-blue-700"
                : "border-zinc-300 text-zinc-600"
            }`}
          >
            <input
              type="checkbox"
              checked={categories.includes(option.value)}
              onChange={() => toggleCategory(option.value)}
              className="h-3.5 w-3.5"
            />
            {option.label}
          </label>
        ))}
      </div>

      <p className="text-xs text-zinc-500">
        Preview uses relevance sort. Saved sources sync by newest submissions first.
      </p>

      {(preview || previewError) && (
        <div className="w-full rounded-lg border border-zinc-200 bg-white p-4 space-y-3">
          {previewError && <p className="text-sm text-red-600">{previewError}</p>}
          {preview && (
            <>
              <div className="space-y-1">
                <p className="text-xs font-medium uppercase tracking-wide text-zinc-500">Built query</p>
                <code className="block rounded bg-zinc-50 px-2 py-1 text-xs text-zinc-700 whitespace-pre-wrap">
                  {preview.built_query}
                </code>
              </div>
              {preview.items.length === 0 ? (
                <p className="text-sm text-zinc-500">No matching papers found.</p>
              ) : (
                <div className="space-y-3">
                  {preview.items.map((item) => (
                    <div key={item.id} className="rounded border border-zinc-200 p-3">
                      <div className="flex items-center justify-between gap-3">
                        <p className="text-sm font-semibold text-zinc-900">{item.title}</p>
                        {item.published && (
                          <span className="shrink-0 text-xs text-zinc-500">
                            {new Date(item.published).toLocaleDateString()}
                          </span>
                        )}
                      </div>
                      <p className="mt-1 text-xs text-zinc-600">
                        {item.authors.slice(0, 4).join(", ")}
                      </p>
                      {item.categories.length > 0 && (
                        <p className="mt-1 text-xs text-zinc-500">
                          {item.categories.join(", ")}
                        </p>
                      )}
                      <p className="mt-2 line-clamp-3 text-sm text-zinc-700">{item.summary}</p>
                    </div>
                  ))}
                </div>
              )}
            </>
          )}
        </div>
      )}
    </>
  );
}
