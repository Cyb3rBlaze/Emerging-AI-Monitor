import { api } from "@/lib/api";
import Link from "next/link";
import { notFound } from "next/navigation";
import { FindingActions } from "../actions";
import { EnrichButton } from "./enrich-button";
import { MetricsChart } from "./metrics-chart";
import { MonitorButton } from "./monitor-button";

export const dynamic = "force-dynamic";

function ScoreBadge({ label, value, color }: { label: string; value: number; color: string }) {
  return (
    <span className={`inline-flex items-center gap-1 rounded px-2 py-1 text-xs font-medium ${color}`}>
      {label}: {value}/10
    </span>
  );
}

function ScoreBar({ label, value, color }: { label: string; value: number; color: string }) {
  return (
    <div>
      <div className="flex justify-between text-xs mb-1">
        <span className="text-zinc-600">{label}</span>
        <span className="font-medium text-zinc-900">{value}/10</span>
      </div>
      <div className="h-2 bg-zinc-100 rounded-full overflow-hidden">
        <div
          className={`h-full rounded-full ${color}`}
          style={{ width: `${value * 10}%` }}
        />
      </div>
    </div>
  );
}

export default async function FindingDetailPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;

  let finding;
  try {
    finding = await api.listFindings({ limit: 200 }).then(
      (all) => all.find((f) => f.id === id)
    );
  } catch {
    notFound();
  }

  if (!finding) notFound();

  const meta = finding.metadata_ || {};
  const splashFactor = finding.splash_factor;
  const legitimacyScore = finding.legitimacy_score;
  const sessionId = (meta.session_id as string) || "";
  const analyzedAt = (meta.analyzed_at as string) || finding.created_at;
  const userQuery = meta.user_query as string | null;
  const docsAnalyzed = meta.documents_analyzed as number | null;

  // Fetch linked documents
  let linkedDocs: Awaited<ReturnType<typeof api.getDocument>>[] = [];
  if (finding.document_ids.length > 0) {
    linkedDocs = await Promise.all(
      finding.document_ids.map((docId) => api.getDocument(docId))
    );
  }

  return (
    <div>
      <Link href="/findings" className="text-sm text-blue-600 hover:underline mb-4 inline-block">
        &larr; Back to Findings
      </Link>

      <div className="animate-in" style={{ animationDelay: "0ms" }}>
        <div className="flex items-center gap-2 flex-wrap mb-2">
          <span className={`inline-flex items-center gap-1 rounded px-2 py-1 text-xs font-medium ${
            finding.status === "new"
              ? "bg-blue-100 text-blue-800"
              : finding.status === "reviewed"
              ? "bg-green-100 text-green-800"
              : "bg-zinc-100 text-zinc-600"
          }`}>
            {finding.status}
          </span>
          <ScoreBadge label="Importance" value={finding.importance} color="bg-amber-100 text-amber-800" />
          <ScoreBadge label="Splash" value={splashFactor} color="bg-purple-100 text-purple-800" />
          <ScoreBadge
            label="Legitimacy"
            value={legitimacyScore}
            color={
              legitimacyScore >= 7
                ? "bg-green-100 text-green-800"
                : legitimacyScore >= 4
                ? "bg-yellow-100 text-yellow-800"
                : "bg-red-100 text-red-800"
            }
          />
        </div>

        <h1 className="text-2xl font-bold text-zinc-900 mb-2">{finding.title}</h1>
        <p className="text-zinc-700 mb-6 leading-relaxed">{finding.summary}</p>
      </div>

      {/* Score bars */}
      <div className="animate-in grid grid-cols-3 gap-6 mb-8 p-4 rounded-lg border border-zinc-200 bg-white" style={{ animationDelay: "100ms" }}>
        <ScoreBar label="Importance" value={finding.importance} color="bg-amber-500" />
        <ScoreBar label="Splash Factor" value={splashFactor} color="bg-purple-500" />
        <ScoreBar
          label="Legitimacy"
          value={legitimacyScore}
          color={legitimacyScore >= 7 ? "bg-green-500" : legitimacyScore >= 4 ? "bg-yellow-500" : "bg-red-500"}
        />
      </div>

      {/* Metadata */}
      <div className="animate-in grid grid-cols-2 md:grid-cols-4 gap-4 mb-8" style={{ animationDelay: "150ms" }}>
        <div className="rounded-lg border border-zinc-200 bg-white p-3">
          <p className="text-xs text-zinc-500">Analyzed</p>
          <p className="text-sm font-medium text-zinc-900">{new Date(analyzedAt).toLocaleString()}</p>
        </div>
        {sessionId && (
          <div className="rounded-lg border border-zinc-200 bg-white p-3">
            <p className="text-xs text-zinc-500">Session</p>
            <p className="text-sm font-mono text-zinc-900">{sessionId.slice(0, 8)}</p>
          </div>
        )}
        {docsAnalyzed != null && (
          <div className="rounded-lg border border-zinc-200 bg-white p-3">
            <p className="text-xs text-zinc-500">Docs in session</p>
            <p className="text-sm font-medium text-zinc-900">{docsAnalyzed}</p>
          </div>
        )}
        {userQuery && (
          <div className="rounded-lg border border-zinc-200 bg-white p-3">
            <p className="text-xs text-zinc-500">Query</p>
            <p className="text-sm text-zinc-900 italic">{userQuery}</p>
          </div>
        )}
      </div>

      {/* Actions */}
      <div className="animate-in mb-8 flex items-center gap-3" style={{ animationDelay: "200ms" }}>
        <FindingActions findingId={finding.id} currentStatus={finding.status} />
        <MonitorButton findingId={finding.id} initialWatched={finding.manually_watched} />
      </div>

      {/* Metrics chart */}
      <div className="mb-8">
        <MetricsChart findingId={finding.id} />
      </div>

      {/* Linked documents */}
      <div className="animate-in" style={{ animationDelay: "250ms" }}>
        <div className="flex items-center justify-between mb-3">
          <h2 className="text-lg font-semibold text-zinc-900">
            Linked Documents ({linkedDocs.length})
          </h2>
          <EnrichButton findingId={finding.id} currentDocCount={linkedDocs.length} />
        </div>
        {linkedDocs.length === 0 ? (
          <p className="text-sm text-zinc-500">No linked documents.</p>
        ) : (
          <div className="space-y-3">
            {linkedDocs.map((doc, i) => {
              const metrics = (doc.metadata_?.snapshot_metrics || doc.metadata_?.public_metrics || {}) as Record<string, number>;
              return (
                <Link
                  key={doc.id}
                  href={`/documents/${doc.id}`}
                  className="animate-in block rounded-lg border border-zinc-200 bg-white p-4 hover:border-zinc-400 transition-colors"
                  style={{ animationDelay: `${300 + i * 50}ms` }}
                >
                  <div className="flex items-center gap-2 mb-2">
                    <span className="inline-block rounded bg-blue-100 text-blue-800 px-1.5 py-0.5 text-xs font-medium">
                      {doc.document_type}
                    </span>
                    {doc.author && (
                      <span className="text-sm font-medium text-zinc-700">{doc.author}</span>
                    )}
                    {doc.published_at && (
                      <span className="text-xs text-zinc-500 ml-auto">
                        {new Date(doc.published_at).toLocaleString()}
                      </span>
                    )}
                  </div>
                  <p className="text-sm text-zinc-900 whitespace-pre-wrap mb-2">{doc.content}</p>
                  {Object.keys(metrics).length > 0 && (
                    <div className="flex gap-4 text-xs text-zinc-500">
                      {metrics.like_count != null && <span>{metrics.like_count} likes</span>}
                      {metrics.retweet_count != null && <span>{metrics.retweet_count} retweets</span>}
                      {metrics.quote_count != null && <span>{metrics.quote_count} quotes</span>}
                      {metrics.impression_count != null && (
                        <span>{metrics.impression_count.toLocaleString()} views</span>
                      )}
                    </div>
                  )}
                </Link>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
