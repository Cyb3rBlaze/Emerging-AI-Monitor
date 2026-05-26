"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";

interface Metrics {
  like_count?: number;
  retweet_count?: number;
  quote_count?: number;
  reply_count?: number;
  bookmark_count?: number;
  impression_count?: number;
}

function MetricCard({
  label,
  snapshot,
  live,
}: {
  label: string;
  snapshot: number;
  live: number | null;
}) {
  const diff = live != null ? live - snapshot : null;
  return (
    <div className="rounded-lg border border-zinc-200 bg-white p-3">
      <p className="text-xs text-zinc-500">{label}</p>
      <p className="text-sm font-semibold text-zinc-900">
        {live != null ? live.toLocaleString() : snapshot.toLocaleString()}
      </p>
      {diff != null && diff !== 0 && (
        <p className={`text-xs mt-0.5 ${diff > 0 ? "text-green-600" : "text-red-600"}`}>
          {diff > 0 ? "+" : ""}{diff.toLocaleString()} since sync
        </p>
      )}
      {live == null && (
        <p className="text-xs text-zinc-400 mt-0.5">snapshot</p>
      )}
    </div>
  );
}

export function LiveMetrics({
  documentId,
  snapshotMetrics,
  snapshotAt,
}: {
  documentId: string;
  snapshotMetrics: Metrics;
  snapshotAt: string | null;
}) {
  const [liveMetrics, setLiveMetrics] = useState<Metrics | null>(null);
  const [liveAt, setLiveAt] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);

  useEffect(() => {
    api.refreshDocumentMetrics(documentId)
      .then((doc) => {
        const meta = doc.metadata_ || {};
        setLiveMetrics((meta.live_metrics || null) as Metrics | null);
        setLiveAt((meta.live_metrics_at || null) as string | null);
      })
      .catch(() => setError(true))
      .finally(() => setLoading(false));
  }, [documentId]);

  const metricKeys: { key: keyof Metrics; label: string }[] = [
    { key: "like_count", label: "Likes" },
    { key: "retweet_count", label: "Retweets" },
    { key: "quote_count", label: "Quotes" },
    { key: "reply_count", label: "Replies" },
    { key: "bookmark_count", label: "Bookmarks" },
    { key: "impression_count", label: "Impressions" },
  ];

  return (
    <div className="animate-in" style={{ animationDelay: "100ms" }}>
      <div className="flex items-center gap-3 mb-3">
        <h2 className="text-lg font-semibold text-zinc-900">Engagement</h2>
        {loading && <span className="text-xs text-zinc-400">Refreshing...</span>}
        {!loading && liveMetrics && liveAt && (
          <span className="text-xs text-green-600">
            Live as of {new Date(liveAt).toLocaleTimeString()}
          </span>
        )}
        {!loading && error && (
          <span className="text-xs text-zinc-400">Using snapshot data</span>
        )}
        {snapshotAt && (
          <span className="text-xs text-zinc-400">
            Synced {new Date(snapshotAt).toLocaleString()}
          </span>
        )}
      </div>
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3">
        {metricKeys.map(({ key, label }) => {
          const snap = snapshotMetrics[key] ?? 0;
          const live = liveMetrics ? (liveMetrics[key] ?? null) : null;
          if (snap === 0 && live === null) return null;
          return (
            <MetricCard
              key={key}
              label={label}
              snapshot={snap}
              live={live}
            />
          );
        })}
      </div>
    </div>
  );
}
