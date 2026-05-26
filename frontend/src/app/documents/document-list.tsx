"use client";

import { useEffect, useState, useCallback, useRef } from "react";
import { api, type Document as DocType, type Source } from "@/lib/api";
import { ClickableCard } from "@/components/ui/clickable-card";

const PAGE_SIZE = 50;
const DEBOUNCE_MS = 300;

function HighlightedText({ text, query }: { text: string; query: string }) {
  if (!query.trim()) {
    return <>{text}</>;
  }
  const escaped = query.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const regex = new RegExp(`(${escaped})`, "gi");
  const parts = text.split(regex);
  return (
    <>
      {parts.map((part, i) =>
        regex.test(part) ? (
          <mark key={i} className="bg-yellow-200 text-zinc-900">
            {part}
          </mark>
        ) : (
          <span key={i}>{part}</span>
        )
      )}
    </>
  );
}

export function DocumentList({ sources }: { sources: Source[] }) {
  const [documents, setDocuments] = useState<DocType[]>([]);
  const [total, setTotal] = useState(0);
  const [offset, setOffset] = useState(0);
  const [loading, setLoading] = useState(true);

  // Filters
  const [search, setSearch] = useState("");
  const [sourceId, setSourceId] = useState("");
  const [after, setAfter] = useState("");
  const [before, setBefore] = useState("");

  const debounceRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const fetchDocs = useCallback(async (newOffset: number, searchOverride?: string) => {
    setLoading(true);
    try {
      const q = searchOverride !== undefined ? searchOverride : search;
      const res = await api.listDocuments({
        limit: PAGE_SIZE,
        offset: newOffset,
        ...(q ? { search: q } : {}),
        ...(sourceId ? { source_id: sourceId } : {}),
        ...(after ? { after } : {}),
        ...(before ? { before } : {}),
      });
      setDocuments(res.items);
      setTotal(res.total);
      setOffset(newOffset);
    } finally {
      setLoading(false);
    }
  }, [search, sourceId, after, before]);

  // Initial load and filter changes (non-search)
  useEffect(() => {
    fetchDocs(0);
  }, [sourceId, after, before]); // eslint-disable-line react-hooks/exhaustive-deps

  function handleSearchInput(value: string) {
    setSearch(value);
    if (debounceRef.current) clearTimeout(debounceRef.current);
    debounceRef.current = setTimeout(() => {
      fetchDocs(0, value);
    }, DEBOUNCE_MS);
  }

  function clearFilters() {
    setSearch("");
    setSourceId("");
    setAfter("");
    setBefore("");
    fetchDocs(0, "");
  }

  async function handleDelete(docId: string) {
    if (!confirm("Delete this document?")) return;
    await api.deleteDocument(docId);
    setDocuments((prev) => prev.filter((d) => d.id !== docId));
    setTotal((prev) => prev - 1);
  }

  const hasFilters = search || sourceId || after || before;

  return (
    <div>
      <div className="flex items-center justify-between mb-3">
        <h2 className="text-lg font-semibold text-zinc-900">
          Recent Documents
          {!loading && (
            <span className="text-sm font-normal text-zinc-500 ml-2">
              (showing {total === 0 ? 0 : offset + 1}–{Math.min(offset + documents.length, total)} of {total})
            </span>
          )}
        </h2>
        {hasFilters && (
          <button
            onClick={clearFilters}
            className="text-xs text-blue-600 hover:underline"
          >
            Clear filters
          </button>
        )}
      </div>

      {/* Filters */}
      <div className="flex flex-wrap items-end gap-3 mb-4">
        <input
          value={search}
          onChange={(e) => handleSearchInput(e.target.value)}
          placeholder="Search content or author..."
          className="rounded border border-zinc-300 px-2 py-1.5 text-sm w-64"
        />

        <select
          value={sourceId}
          onChange={(e) => setSourceId(e.target.value)}
          className="rounded border border-zinc-300 px-2 py-1.5 text-sm"
        >
          <option value="">All sources</option>
          {sources.map((s) => (
            <option key={s.id} value={s.id}>{s.name}</option>
          ))}
        </select>

        <label className="flex items-center gap-1 text-sm text-zinc-600">
          After
          <input
            type="date"
            value={after}
            onChange={(e) => setAfter(e.target.value)}
            className="rounded border border-zinc-300 px-2 py-1.5 text-sm"
          />
        </label>

        <label className="flex items-center gap-1 text-sm text-zinc-600">
          Before
          <input
            type="date"
            value={before}
            onChange={(e) => setBefore(e.target.value)}
            className="rounded border border-zinc-300 px-2 py-1.5 text-sm"
          />
        </label>
      </div>

      {/* Document list */}
      {loading ? (
        <p className="text-sm text-zinc-500 py-4">Loading...</p>
      ) : documents.length === 0 ? (
        <p className="text-sm text-zinc-500 py-4">
          {hasFilters ? "No documents match your filters." : "No documents yet. Sync a source to ingest content."}
        </p>
      ) : (
        <div className="space-y-3">
          {documents.map((doc) => (
            <ClickableCard key={doc.id} href={`/documents/${doc.id}`} className="rounded-lg border border-zinc-200 bg-white p-4 hover:border-zinc-400 transition-colors">
              <div className="flex items-start justify-between mb-2">
                <div className="flex items-center gap-2">
                  <span className="inline-block rounded bg-blue-100 text-blue-800 px-1.5 py-0.5 text-xs font-medium">
                    {doc.document_type}
                  </span>
                  {doc.author && (
                    <span className="text-sm font-medium text-zinc-700">
                      <HighlightedText text={doc.author} query={search} />
                    </span>
                  )}
                </div>
                {doc.published_at && (
                  <span className="text-xs text-zinc-500">
                    {new Date(doc.published_at).toLocaleString()}
                  </span>
                )}
              </div>
              <p className="text-sm text-zinc-900 whitespace-pre-wrap mb-2">
                {doc.title && (
                  <span className="block font-semibold mb-1">
                    <HighlightedText text={doc.title} query={search} />
                  </span>
                )}
                <HighlightedText text={doc.content} query={search} />
              </p>
              <div className="flex items-center gap-2">
                {doc.url && (
                  <a
                    href={doc.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="rounded-md border border-zinc-200 bg-white px-2.5 py-1.5 text-xs font-medium text-zinc-700 hover:bg-zinc-50 hover:border-zinc-300"
                  >
                    View original
                  </a>
                )}
                <button
                  onClick={() => handleDelete(doc.id)}
                  className="rounded-md border border-red-200 bg-white px-2.5 py-1.5 text-xs font-medium text-red-600 hover:bg-red-50 hover:border-red-300"
                >
                  Delete
                </button>
              </div>
            </ClickableCard>
          ))}
        </div>
      )}

      {/* Pagination */}
      {total > 0 && (
        <div className="flex items-center justify-between mt-6 pt-4 border-t border-zinc-200">
          <button
            onClick={() => fetchDocs(Math.max(0, offset - PAGE_SIZE))}
            disabled={offset === 0 || loading}
            className="rounded-md border border-zinc-300 px-3 py-1.5 text-sm text-zinc-700 hover:bg-zinc-100 disabled:opacity-30 disabled:cursor-not-allowed"
          >
            Previous 50
          </button>
          <span className="text-sm text-zinc-500">
            Page {Math.floor(offset / PAGE_SIZE) + 1} of {Math.ceil(total / PAGE_SIZE)}
          </span>
          <button
            onClick={() => fetchDocs(offset + PAGE_SIZE)}
            disabled={offset + PAGE_SIZE >= total || loading}
            className="rounded-md border border-zinc-300 px-3 py-1.5 text-sm text-zinc-700 hover:bg-zinc-100 disabled:opacity-30 disabled:cursor-not-allowed"
          >
            Next 50
          </button>
        </div>
      )}
    </div>
  );
}
