"use client";

import { useState } from "react";
import { api, type Document } from "@/lib/api";

export function LinkedDocs({ documentIds }: { documentIds: string[] }) {
  const [expanded, setExpanded] = useState(false);
  const [docs, setDocs] = useState<Document[]>([]);
  const [loading, setLoading] = useState(false);

  async function handleToggle() {
    if (expanded) {
      setExpanded(false);
      return;
    }
    if (docs.length === 0) {
      setLoading(true);
      try {
        const fetched = await Promise.all(
          documentIds.map((id) => api.getDocument(id))
        );
        setDocs(fetched);
      } finally {
        setLoading(false);
      }
    }
    setExpanded(true);
  }

  return (
    <div>
      <button
        onClick={handleToggle}
        className="rounded-md border border-zinc-200 bg-white px-2.5 py-1.5 text-xs font-medium text-zinc-700 hover:bg-zinc-50 hover:border-zinc-300"
      >
        {loading
          ? "Loading..."
          : expanded
          ? `Hide ${documentIds.length} doc${documentIds.length !== 1 ? "s" : ""}`
          : `${documentIds.length} linked doc${documentIds.length !== 1 ? "s" : ""}`}
      </button>

      {expanded && docs.length > 0 && (
        <div className="mt-2 space-y-2">
          {docs.map((doc) => (
            <a
              key={doc.id}
              href={`/documents/${doc.id}`}
              className="block rounded border border-zinc-100 bg-zinc-50 p-3 hover:border-zinc-300 transition-colors"
            >
              <div className="flex items-center gap-2 mb-1">
                <span className="inline-block rounded bg-blue-100 text-blue-800 px-1.5 py-0.5 text-xs font-medium">
                  {doc.document_type}
                </span>
                {doc.author && (
                  <span className="text-xs font-medium text-zinc-700">{doc.author}</span>
                )}
                {doc.published_at && (
                  <span className="text-xs text-zinc-500">
                    {new Date(doc.published_at).toLocaleString()}
                  </span>
                )}
              </div>
              <p className="text-xs text-zinc-800 whitespace-pre-wrap line-clamp-3">{doc.content}</p>
              {doc.url && (
                <span className="inline-block mt-1 text-xs text-blue-600">
                  View original &rarr;
                </span>
              )}
            </a>
          ))}
        </div>
      )}
    </div>
  );
}
