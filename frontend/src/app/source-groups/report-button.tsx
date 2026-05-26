"use client";

import { useMemo, useState } from "react";
import Link from "next/link";
import { api, apiAssetUrl, type DailyReportFinding, type DailyReportResponse, type SourceGroup } from "@/lib/api";

function score(finding: DailyReportFinding) {
  return finding.importance * 3 + finding.splash_factor * 2 + finding.legitimacy_score * 2;
}

function ScoreBadge({ label, value, color }: { label: string; value: number; color: string }) {
  return (
    <span className={`inline-flex items-center gap-1 rounded px-1.5 py-0.5 text-xs font-medium ${color}`}>
      {label}: {value}/10
    </span>
  );
}

export function GenerateReportButton({ groups }: { groups: SourceGroup[] }) {
  const [open, setOpen] = useState(false);
  const [selectedIds, setSelectedIds] = useState<string[]>(groups.map((group) => group.id));
  const [query, setQuery] = useState("");
  const [syncFirst, setSyncFirst] = useState(true);
  const [ignoreHistory, setIgnoreHistory] = useState(false);
  const [loading, setLoading] = useState(false);
  const [report, setReport] = useState<DailyReportResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const selectedCount = selectedIds.length;
  const orderedGroups = useMemo(
    () => groups.filter((group) => selectedIds.includes(group.id)),
    [groups, selectedIds]
  );

  function toggleGroup(groupId: string) {
    setSelectedIds((current) =>
      current.includes(groupId)
        ? current.filter((id) => id !== groupId)
        : [...current, groupId]
    );
  }

  async function handleGenerate() {
    if (selectedIds.length === 0) return;
    setLoading(true);
    setError(null);
    try {
      const result = await api.generateDailyReport({
        source_group_ids: selectedIds,
        ...(query.trim() ? { query: query.trim() } : {}),
        sync_first: syncFirst,
        ignore_history: ignoreHistory,
      });
      setReport(result);
      setOpen(false);
    } catch {
      setError("Report generation failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="w-full">
      <div className="flex items-center gap-3">
        <button
          onClick={() => setOpen((value) => !value)}
          className="rounded-md bg-zinc-900 px-3 py-1.5 text-sm font-medium text-white hover:bg-zinc-700"
        >
          {open ? "Close Report Builder" : "Generate Report"}
        </button>
        {report && (
          <span className="flex items-center gap-3 text-sm text-zinc-500">
            <span>{report.findings_created} findings from {report.documents_analyzed} docs</span>
            <Link href={`/daily-reports/${report.saved_report_id}`} className="text-blue-600 hover:underline">
              Open saved report
            </Link>
            <a
              href={apiAssetUrl(report.saved_report_pdf_url)}
              target="_blank"
              rel="noopener noreferrer"
              className="text-blue-600 hover:underline"
            >
              Open PDF
            </a>
            <a
              href={apiAssetUrl(report.saved_report_txt_url)}
              target="_blank"
              rel="noopener noreferrer"
              className="text-blue-600 hover:underline"
            >
              Open TXT
            </a>
          </span>
        )}
        {error && <span className="text-sm text-red-600">{error}</span>}
      </div>

      {open && (
        <div className="mt-4 rounded-xl border border-zinc-200 bg-white p-5 space-y-4">
          <div>
            <h2 className="text-lg font-semibold text-zinc-900">Daily Report Builder</h2>
            <p className="text-sm text-zinc-500">
              Select source groups, optionally sync first, then generate a cross-group report.
            </p>
          </div>

          <div className="flex items-center gap-3 flex-wrap">
            <button
              type="button"
              onClick={() => setSelectedIds(groups.map((group) => group.id))}
              className="text-xs text-blue-600 hover:underline"
            >
              Select all
            </button>
            <button
              type="button"
              onClick={() => setSelectedIds([])}
              className="text-xs text-blue-600 hover:underline"
            >
              Clear
            </button>
            <span className="text-xs text-zinc-500">{selectedCount} selected</span>
          </div>

          <div className="grid gap-2 md:grid-cols-2">
            {groups.map((group) => (
              <label
                key={group.id}
                className={`flex items-start gap-3 rounded-lg border p-3 text-sm ${
                  selectedIds.includes(group.id)
                    ? "border-zinc-900 bg-zinc-50"
                    : "border-zinc-200 bg-white"
                }`}
              >
                <input
                  type="checkbox"
                  checked={selectedIds.includes(group.id)}
                  onChange={() => toggleGroup(group.id)}
                  className="mt-0.5 h-4 w-4"
                />
                <span>
                  <span className="block font-medium text-zinc-900">{group.name}</span>
                  <span className="block text-xs text-zinc-500">
                    {group.description || "No description"}
                  </span>
                </span>
              </label>
            ))}
          </div>

          <div className="flex items-center gap-3 flex-wrap">
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Optional focus query for this report"
              className="rounded-md border border-zinc-300 px-3 py-2 text-sm min-w-80"
            />
            <label className="flex items-center gap-2 text-sm text-zinc-600">
              <input
                type="checkbox"
                checked={syncFirst}
                onChange={(e) => setSyncFirst(e.target.checked)}
                className="h-4 w-4"
              />
              Sync before analyze
            </label>
            <label className="flex items-center gap-2 text-sm text-zinc-600">
              <input
                type="checkbox"
                checked={ignoreHistory}
                onChange={(e) => setIgnoreHistory(e.target.checked)}
                className="h-4 w-4"
              />
              Ignore history
            </label>
          </div>

          {selectedCount > 0 && (
            <p className="text-xs text-zinc-500">
              Selected: {orderedGroups.map((group) => group.name).join(", ")}
            </p>
          )}

          <div className="flex items-center gap-3">
            <button
              onClick={handleGenerate}
              disabled={loading || selectedCount === 0}
              className="rounded-md bg-purple-600 px-3 py-2 text-sm font-medium text-white hover:bg-purple-700 disabled:opacity-50"
            >
              {loading ? "Generating..." : "Run Daily Report"}
            </button>
          </div>
        </div>
      )}

      {report && (
        <div className="mt-6 space-y-6">
          <section className="rounded-xl border border-zinc-200 bg-white p-5">
            <div className="flex items-start justify-between gap-4">
              <div>
                <h2 className="text-xl font-semibold text-zinc-900">Generated Report</h2>
                <p className="text-sm text-zinc-500">
                  {new Date(report.generated_at).toLocaleString()}
                </p>
              </div>
              <div className="flex gap-3 text-sm text-zinc-600">
                <span>{report.documents_analyzed} docs analyzed</span>
                <span>{report.findings_created} findings</span>
              </div>
            </div>
            {report.query && (
              <p className="mt-3 text-sm text-zinc-700">
                Focus query: <span className="font-medium">{report.query}</span>
              </p>
            )}
          </section>

          <section className="rounded-xl border border-zinc-200 bg-white p-5">
            <h3 className="text-lg font-semibold text-zinc-900 mb-4">Top Findings</h3>
            {report.top_findings.length === 0 ? (
              <p className="text-sm text-zinc-500">No new findings were generated.</p>
            ) : (
              <div className="space-y-3">
                {report.top_findings.map((finding) => (
                  <Link
                    key={finding.id}
                    href={`/findings/${finding.id}`}
                    className="block rounded-lg border border-zinc-200 p-4 hover:border-zinc-400 transition-colors"
                  >
                    <div className="flex items-center gap-2 flex-wrap mb-2">
                      <span className="rounded bg-zinc-100 px-2 py-0.5 text-xs font-medium text-zinc-700">
                        {finding.source_group_name}
                      </span>
                      <ScoreBadge label="Importance" value={finding.importance} color="bg-amber-100 text-amber-800" />
                      <ScoreBadge label="Splash" value={finding.splash_factor} color="bg-purple-100 text-purple-800" />
                      <ScoreBadge
                        label="Legitimacy"
                        value={finding.legitimacy_score}
                        color={
                          finding.legitimacy_score >= 7
                            ? "bg-green-100 text-green-800"
                            : finding.legitimacy_score >= 4
                              ? "bg-yellow-100 text-yellow-800"
                              : "bg-red-100 text-red-800"
                        }
                      />
                    </div>
                    <div className="mb-1 text-sm font-semibold text-zinc-900">{finding.title}</div>
                    <p className="text-sm text-zinc-700">{finding.summary}</p>
                    <p className="mt-2 text-xs text-zinc-500">Score: {score(finding)}</p>
                  </Link>
                ))}
              </div>
            )}
          </section>

          <section className="space-y-4">
            {report.groups.map((group) => (
              <div key={group.source_group_id} className="rounded-xl border border-zinc-200 bg-white p-5">
                <div className="flex items-start justify-between gap-4 mb-4">
                  <div>
                    <h3 className="text-lg font-semibold text-zinc-900">{group.source_group_name}</h3>
                    <p className="text-sm text-zinc-500">
                      {group.findings_created} findings from {group.documents_analyzed} docs analyzed
                    </p>
                  </div>
                  <div className="text-xs text-zinc-500 space-y-1 text-right">
                    <div>{group.new_raw_items} new raw items</div>
                    <div>{group.new_documents} new documents</div>
                  </div>
                </div>

                {group.findings.length === 0 ? (
                  <p className="text-sm text-zinc-500">No new findings for this group.</p>
                ) : (
                  <div className="space-y-3">
                    {group.findings.map((finding) => (
                      <Link
                        key={finding.id}
                        href={`/findings/${finding.id}`}
                        className="block rounded-lg border border-zinc-200 p-4 hover:border-zinc-400 transition-colors"
                      >
                        <div className="flex items-center gap-2 flex-wrap mb-2">
                          <ScoreBadge label="Importance" value={finding.importance} color="bg-amber-100 text-amber-800" />
                          <ScoreBadge label="Splash" value={finding.splash_factor} color="bg-purple-100 text-purple-800" />
                          <ScoreBadge
                            label="Legitimacy"
                            value={finding.legitimacy_score}
                            color={
                              finding.legitimacy_score >= 7
                                ? "bg-green-100 text-green-800"
                                : finding.legitimacy_score >= 4
                                  ? "bg-yellow-100 text-yellow-800"
                                  : "bg-red-100 text-red-800"
                            }
                          />
                        </div>
                        <div className="mb-1 text-sm font-semibold text-zinc-900">{finding.title}</div>
                        <p className="text-sm text-zinc-700">{finding.summary}</p>
                      </Link>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </section>
        </div>
      )}
    </div>
  );
}
