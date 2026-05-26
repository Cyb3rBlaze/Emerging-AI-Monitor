import { api } from "@/lib/api";
import Link from "next/link";
import { notFound } from "next/navigation";
import { LiveMetrics } from "./live-metrics";

export const dynamic = "force-dynamic";

export default async function DocumentDetailPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;

  let doc;
  try {
    doc = await api.getDocument(id);
  } catch {
    notFound();
  }

  if (!doc) notFound();

  const meta = doc.metadata_ || {};
  const snapshotMetrics = (meta.snapshot_metrics || meta.public_metrics || {}) as Record<string, number>;
  const snapshotAt = (meta.snapshot_at || null) as string | null;
  const entities = (meta.entities || {}) as Record<string, unknown[]>;
  const referencedTweets = (meta.referenced_tweets || []) as { type: string; id: string }[];
  const conversationId = meta.conversation_id as string | undefined;

  // Fetch findings that reference this document
  const allFindings = await api.listFindings({ limit: 200 });
  const relatedFindings = allFindings.filter((f) => f.document_ids.includes(doc.id));

  return (
    <div>
      <Link href="/documents" className="text-sm text-blue-600 hover:underline mb-4 inline-block">
        &larr; Back to Documents
      </Link>

      {/* Header */}
      <div className="animate-in" style={{ animationDelay: "0ms" }}>
        <div className="flex items-center gap-2 mb-3">
          <span className="inline-block rounded bg-blue-100 text-blue-800 px-2 py-1 text-xs font-medium">
            {doc.document_type}
          </span>
          {doc.author && (
            <span className="text-sm font-semibold text-zinc-900">{doc.author}</span>
          )}
        </div>
        {doc.title && (
          <h1 className="text-2xl font-bold text-zinc-900 mb-2">{doc.title}</h1>
        )}
        {doc.published_at && (
          <p className="text-sm text-zinc-500 mb-4">
            Published {new Date(doc.published_at).toLocaleString()}
          </p>
        )}
      </div>

      {/* Content */}
      <div
        className="animate-in rounded-lg border border-zinc-200 bg-white p-5 mb-6"
        style={{ animationDelay: "50ms" }}
      >
        {doc.title && (
          <p className="text-xs font-medium uppercase tracking-wide text-zinc-500 mb-2">
            Abstract
          </p>
        )}
        <p className="text-zinc-900 leading-relaxed whitespace-pre-wrap">{doc.content}</p>
        {doc.url && (
          <a
            href={doc.url}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-block mt-4 text-sm text-blue-600 hover:underline"
          >
            View original &rarr;
          </a>
        )}
        {typeof meta.pdf_url === "string" && meta.pdf_url && (
          <a
            href={meta.pdf_url}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-block mt-4 ml-4 text-sm text-blue-600 hover:underline"
          >
            Open PDF &rarr;
          </a>
        )}
      </div>

      {/* Live engagement metrics */}
      {Object.keys(snapshotMetrics).length > 0 && (
        <div className="mb-6">
          <LiveMetrics
            documentId={doc.id}
            snapshotMetrics={snapshotMetrics}
            snapshotAt={snapshotAt}
          />
        </div>
      )}

      {/* Referenced tweets */}
      {referencedTweets.length > 0 && (
        <div className="animate-in mb-6" style={{ animationDelay: "150ms" }}>
          <h2 className="text-lg font-semibold text-zinc-900 mb-3">Referenced Tweets</h2>
          <div className="space-y-2">
            {referencedTweets.map((ref, i) => (
              <div key={i} className="rounded border border-zinc-200 bg-white p-3 flex items-center justify-between">
                <div className="text-sm">
                  <span className="inline-block rounded bg-zinc-100 text-zinc-700 px-1.5 py-0.5 text-xs font-medium mr-2">
                    {ref.type.replace("_", " ")}
                  </span>
                  <span className="text-zinc-500 font-mono text-xs">{ref.id}</span>
                </div>
                <a
                  href={`https://x.com/i/status/${ref.id}`}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-xs text-blue-600 hover:underline"
                >
                  View on X
                </a>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Entities (URLs, mentions, hashtags) */}
      {(entities.urls || entities.mentions || entities.hashtags) && (
        <div className="animate-in mb-6" style={{ animationDelay: "200ms" }}>
          <h2 className="text-lg font-semibold text-zinc-900 mb-3">Entities</h2>
          <div className="rounded-lg border border-zinc-200 bg-white p-4 space-y-3">
            {entities.urls && (entities.urls as { expanded_url?: string; display_url?: string }[]).length > 0 && (
              <div>
                <p className="text-xs font-medium text-zinc-500 mb-1">Links</p>
                <div className="space-y-1">
                  {(entities.urls as { expanded_url?: string; display_url?: string }[]).map((u, i) => (
                    <a
                      key={i}
                      href={u.expanded_url || "#"}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="block text-sm text-blue-600 hover:underline truncate"
                    >
                      {u.display_url || u.expanded_url}
                    </a>
                  ))}
                </div>
              </div>
            )}
            {entities.mentions && (entities.mentions as { username?: string }[]).length > 0 && (
              <div>
                <p className="text-xs font-medium text-zinc-500 mb-1">Mentions</p>
                <div className="flex flex-wrap gap-1">
                  {(entities.mentions as { username?: string }[]).map((m, i) => (
                    <a
                      key={i}
                      href={`https://x.com/${m.username}`}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-block rounded bg-blue-50 text-blue-700 px-2 py-0.5 text-xs hover:bg-blue-100"
                    >
                      @{m.username}
                    </a>
                  ))}
                </div>
              </div>
            )}
            {entities.hashtags && (entities.hashtags as { tag?: string }[]).length > 0 && (
              <div>
                <p className="text-xs font-medium text-zinc-500 mb-1">Hashtags</p>
                <div className="flex flex-wrap gap-1">
                  {(entities.hashtags as { tag?: string }[]).map((h, i) => (
                    <span key={i} className="inline-block rounded bg-zinc-100 text-zinc-700 px-2 py-0.5 text-xs">
                      #{h.tag}
                    </span>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Conversation thread */}
      {conversationId && (
        <div className="animate-in mb-6" style={{ animationDelay: "250ms" }}>
          <h2 className="text-lg font-semibold text-zinc-900 mb-3">Conversation</h2>
          <a
            href={`https://x.com/i/status/${conversationId}`}
            target="_blank"
            rel="noopener noreferrer"
            className="text-sm text-blue-600 hover:underline"
          >
            View full thread on X &rarr;
          </a>
        </div>
      )}

      {/* Related findings */}
      {relatedFindings.length > 0 && (
        <div className="animate-in" style={{ animationDelay: "300ms" }}>
          <h2 className="text-lg font-semibold text-zinc-900 mb-3">
            Related Findings ({relatedFindings.length})
          </h2>
          <div className="space-y-2">
            {relatedFindings.map((f) => (
              <Link
                key={f.id}
                href={`/findings/${f.id}`}
                className="block rounded border border-zinc-200 bg-white p-3 hover:border-zinc-400 transition-colors"
              >
                <div className="flex items-center gap-2 mb-1">
                  <span className="inline-block rounded bg-amber-100 text-amber-800 px-1.5 py-0.5 text-xs font-medium">
                    {f.importance}/10
                  </span>
                  <span className="text-sm font-medium text-zinc-900">{f.title}</span>
                </div>
                <p className="text-xs text-zinc-600 line-clamp-2">{f.summary}</p>
              </Link>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
