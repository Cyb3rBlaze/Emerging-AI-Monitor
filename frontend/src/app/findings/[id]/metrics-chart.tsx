"use client";

import { useEffect, useState } from "react";
import { api, type FindingMetricPoint } from "@/lib/api";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
  Legend,
} from "recharts";

function formatTimestamp(ts: string) {
  const d = new Date(ts);
  return `${d.toLocaleDateString()} ${d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}`;
}

export function MetricsChart({ findingId }: { findingId: string }) {
  const [metrics, setMetrics] = useState<FindingMetricPoint[]>([]);
  const [loading, setLoading] = useState(true);
  const [pulling, setPulling] = useState(false);

  async function fetchMetrics() {
    setLoading(true);
    try {
      const data = await api.getFindingMetrics(findingId);
      setMetrics(data);
    } finally {
      setLoading(false);
    }
  }

  async function handlePull() {
    setPulling(true);
    try {
      await api.pullMetrics(findingId);
      await fetchMetrics();
    } finally {
      setPulling(false);
    }
  }

  useEffect(() => {
    fetchMetrics();
  }, [findingId]); // eslint-disable-line react-hooks/exhaustive-deps

  // Check if there's a gap > 1 hour from last data point to now
  const now = Date.now();
  const lastPoint = metrics.length > 0 ? new Date(metrics[metrics.length - 1].timestamp).getTime() : null;
  const hasGap = lastPoint != null && now - lastPoint > 3600_000;

  // Build chart data with numeric timestamps for proportional spacing
  const chartData = metrics.map((m) => ({
    ts: new Date(m.timestamp).getTime(),
    wes: Math.round(m.wes),
    reach: m.reach,
    ...m.breakdown,
  }));

  if (hasGap && metrics.length > 0) {
    const last = metrics[metrics.length - 1];
    chartData.push({
      ts: now,
      wes: Math.round(last.wes),
      reach: last.reach,
      ...last.breakdown,
    });
  }

  const tickFormatter = (ts: number) => {
    const d = new Date(ts);
    return `${d.toLocaleDateString([], { month: "short", day: "numeric" })} ${d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}`;
  };

  const tooltipLabelFormatter = (ts: unknown) => formatTimestamp(new Date(Number(ts)).toISOString());

  const xAxisProps = {
    dataKey: "ts" as const,
    type: "number" as const,
    scale: "time" as const,
    domain: ["dataMin", "dataMax"] as [string, string],
    tickFormatter,
    tick: { fontSize: 10, fill: "#71717a" },
  };

  return (
    <div className="animate-in" style={{ animationDelay: "200ms" }}>
      <div className="flex items-center justify-between mb-3">
        <h2 className="text-lg font-semibold text-zinc-900">Engagement Over Time</h2>
        <button
          onClick={handlePull}
          disabled={pulling}
          className="rounded-md bg-zinc-900 px-3 py-1.5 text-sm font-medium text-white hover:bg-zinc-700 disabled:opacity-50"
        >
          {pulling ? "Syncing..." : "Sync Metrics"}
        </button>
      </div>

      {loading ? (
        <div className="rounded-lg border border-zinc-200 bg-white p-8 text-center">
          <p className="text-sm text-zinc-500">Loading metrics...</p>
        </div>
      ) : metrics.length === 0 ? (
        <div className="rounded-lg border border-zinc-200 bg-white p-8 text-center">
          <p className="text-sm text-zinc-500 mb-3">No metrics collected yet.</p>
          <button
            onClick={handlePull}
            disabled={pulling}
            className="text-sm text-blue-600 hover:underline"
          >
            Pull first data point
          </button>
        </div>
      ) : (
        <div className="rounded-lg border border-zinc-200 bg-white p-4">
          {hasGap && (
            <p className="text-xs text-amber-600 mb-2">
              Gap detected: last data point was {Math.round((now - lastPoint!) / 3600_000)}h ago. Dotted line shows projection.
            </p>
          )}

          {/* WES Chart */}
          <div className="mb-6">
            <h3 className="text-sm font-medium text-zinc-700 mb-2">Weighted Engagement Score (WES)</h3>
            <ResponsiveContainer width="100%" height={250}>
              <LineChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#f4f4f5" />
                <XAxis {...xAxisProps} />
                <YAxis tick={{ fontSize: 10, fill: "#71717a" }} />
                <Tooltip
                  contentStyle={{ fontSize: 12, borderRadius: 8 }}
                  labelStyle={{ fontWeight: 600 }}
                  labelFormatter={tooltipLabelFormatter}
                />
                <Line
                  type="monotone"
                  dataKey="wes"
                  stroke="#8b5cf6"
                  strokeWidth={2}
                  dot={{ r: 3 }}
                  strokeDasharray={hasGap ? undefined : undefined}
                  name="WES"
                />
              </LineChart>
            </ResponsiveContainer>
          </div>

          {/* Reach Chart */}
          <div className="mb-6">
            <h3 className="text-sm font-medium text-zinc-700 mb-2">Total Reach (Impressions)</h3>
            <ResponsiveContainer width="100%" height={200}>
              <LineChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#f4f4f5" />
                <XAxis {...xAxisProps} />
                <YAxis tick={{ fontSize: 10, fill: "#71717a" }} />
                <Tooltip
                  contentStyle={{ fontSize: 12, borderRadius: 8 }}
                  labelFormatter={tooltipLabelFormatter}
                  formatter={(value) => [Number(value).toLocaleString(), "Impressions"]}
                />
                <Line
                  type="monotone"
                  dataKey="reach"
                  stroke="#2563eb"
                  strokeWidth={2}
                  dot={{ r: 3 }}
                  name="Reach"
                />
              </LineChart>
            </ResponsiveContainer>
          </div>

          {/* Breakdown Chart */}
          <div>
            <h3 className="text-sm font-medium text-zinc-700 mb-2">Engagement Breakdown</h3>
            <ResponsiveContainer width="100%" height={250}>
              <LineChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#f4f4f5" />
                <XAxis {...xAxisProps} />
                <YAxis tick={{ fontSize: 10, fill: "#71717a" }} />
                <Tooltip contentStyle={{ fontSize: 12, borderRadius: 8 }} labelFormatter={tooltipLabelFormatter} />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <Line type="monotone" dataKey="total_likes" stroke="#f59e0b" strokeWidth={1.5} dot={false} name="Likes" />
                <Line type="monotone" dataKey="total_retweets" stroke="#10b981" strokeWidth={1.5} dot={false} name="Retweets" />
                <Line type="monotone" dataKey="total_quotes" stroke="#8b5cf6" strokeWidth={1.5} dot={false} name="Quotes" />
                <Line type="monotone" dataKey="total_replies" stroke="#6b7280" strokeWidth={1.5} dot={false} name="Replies" />
                <Line type="monotone" dataKey="total_bookmarks" stroke="#ec4899" strokeWidth={1.5} dot={false} name="Bookmarks" />
              </LineChart>
            </ResponsiveContainer>
          </div>

          {/* Latest numbers */}
          {metrics.length > 0 && (
            <div className="grid grid-cols-2 md:grid-cols-6 gap-3 mt-4 pt-4 border-t border-zinc-100">
              <div>
                <p className="text-xs text-zinc-500">WES</p>
                <p className="text-sm font-semibold text-purple-700">{Math.round(metrics[metrics.length - 1].wes).toLocaleString()}</p>
              </div>
              <div>
                <p className="text-xs text-zinc-500">Reach</p>
                <p className="text-sm font-semibold text-blue-700">{metrics[metrics.length - 1].reach.toLocaleString()}</p>
              </div>
              {Object.entries(metrics[metrics.length - 1].breakdown).map(([key, val]) => (
                <div key={key}>
                  <p className="text-xs text-zinc-500">{key.replace("total_", "").replace("_", " ")}</p>
                  <p className="text-sm font-semibold text-zinc-900">{(val as number).toLocaleString()}</p>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
