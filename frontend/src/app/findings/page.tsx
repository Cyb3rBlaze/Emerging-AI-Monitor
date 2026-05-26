import { api, type Finding } from "@/lib/api";
import { ClickableCard } from "@/components/ui/clickable-card";
import { FindingActions } from "./actions";
import { LinkedDocs } from "./linked-docs";
import { ShowDismissed } from "./show-dismissed";
import { TrackedFindingsWidget } from "./tracked-widget";

export const dynamic = "force-dynamic";

function ScoreBadge({ label, value, color }: { label: string; value: number; color: string }) {
  return (
    <span className={`inline-flex items-center gap-1 rounded px-1.5 py-0.5 text-xs font-medium ${color}`}>
      {label}: {value}/10
    </span>
  );
}

function groupBySession(findings: Finding[]): { sessionId: string; analyzedAt: string; query: string | null; findings: Finding[] }[] {
  const sessions: Map<string, { analyzedAt: string; query: string | null; findings: Finding[] }> = new Map();

  for (const f of findings) {
    const sessionId = (f.metadata_?.session_id as string) || "legacy";
    const analyzedAt = (f.metadata_?.analyzed_at as string) || f.created_at;
    const query = (f.metadata_?.user_query as string) || null;

    if (!sessions.has(sessionId)) {
      sessions.set(sessionId, { analyzedAt, query, findings: [] });
    }
    sessions.get(sessionId)!.findings.push(f);
  }

  return Array.from(sessions.entries()).map(([sessionId, data]) => ({
    sessionId,
    ...data,
    findings: data.findings.sort((a, b) => {
      const scoreA = a.importance * 3 + a.splash_factor * 2 + a.legitimacy_score * 2;
      const scoreB = b.importance * 3 + b.splash_factor * 2 + b.legitimacy_score * 2;
      return scoreB - scoreA;
    }),
  }));
}

export default async function FindingsPage({
  searchParams,
}: {
  searchParams: Promise<{ show_dismissed?: string }>;
}) {
  const params = await searchParams;
  const showDismissed = params.show_dismissed === "true";
  const allFindings = await api.listFindings({ limit: 200 });
  const findings = showDismissed
    ? allFindings
    : allFindings.filter((f) => f.status !== "dismissed");
  const dismissedCount = allFindings.length - allFindings.filter((f) => f.status !== "dismissed").length;
  const watchlisted = findings.filter((f) => f.manually_watched);
  const recentTracked = findings.filter((f) => f.is_recent && !f.manually_watched);
  const sessions = groupBySession(findings);

  return (
    <div>
      <div className="flex items-center justify-between mb-6 animate-in" style={{ animationDelay: "0ms" }}>
        <h1 className="text-2xl font-bold text-zinc-900">Findings</h1>
        {dismissedCount > 0 && (
          <ShowDismissed showing={showDismissed} count={dismissedCount} />
        )}
      </div>

      <TrackedFindingsWidget watchlisted={watchlisted} recentTracked={recentTracked} />

      {findings.length === 0 ? (
        <p className="text-sm text-zinc-500 animate-in" style={{ animationDelay: "100ms" }}>
          {dismissedCount > 0
            ? "All findings have been dismissed."
            : "No findings yet. Go to Source Groups and click \"Analyze\" to generate findings."}
        </p>
      ) : (
        <div className="space-y-8">
          {sessions.map((session) => {
            const docsAnalyzed = session.findings[0]?.metadata_?.documents_analyzed;
            const historyCount = session.findings[0]?.metadata_?.historical_findings_count;
            return (
              <section key={session.sessionId} className="animate-in" style={{ animationDelay: "100ms" }}>
                <div className="border-b border-zinc-200 pb-2 mb-4">
                  <div className="flex items-center gap-3">
                    <h2 className="text-sm font-semibold text-zinc-700">
                      {new Date(session.analyzedAt).toLocaleString()}
                    </h2>
                    <span className="text-xs text-zinc-400">
                      {session.sessionId === "legacy" ? "" : session.sessionId.slice(0, 8)}
                    </span>
                  </div>
                  <div className="flex items-center gap-3 mt-1 text-xs text-zinc-500">
                    <span>{session.findings.length} finding{session.findings.length !== 1 ? "s" : ""}</span>
                    {docsAnalyzed != null && <span>{String(docsAnalyzed)} docs analyzed</span>}
                    {historyCount != null && Number(historyCount) > 0 && (
                      <span>{String(historyCount)} prior findings as context</span>
                    )}
                    {session.query && (
                      <span className="italic">Query: &quot;{session.query}&quot;</span>
                    )}
                  </div>
                </div>

                <div className="space-y-3">
                  {session.findings.map((f, fi) => (
                    <ClickableCard key={f.id} href={`/findings/${f.id}`} className={`rounded-lg border bg-white p-4 animate-in hover:border-zinc-400 transition-colors ${
                      f.status === "dismissed" ? "border-zinc-100 opacity-60" : "border-zinc-200"
                    }`} style={{ animationDelay: `${150 + fi * 40}ms` }}>
                      <div className="flex items-start justify-between mb-2">
                        <div className="flex items-center gap-2 flex-wrap">
                          <span className={`inline-flex items-center gap-1 rounded px-1.5 py-0.5 text-xs font-medium ${
                            f.status === "new"
                              ? "bg-blue-100 text-blue-800"
                              : f.status === "reviewed"
                              ? "bg-green-100 text-green-800"
                              : "bg-zinc-100 text-zinc-600"
                          }`}>
                            {f.status}
                          </span>
                          <ScoreBadge label="Importance" value={f.importance} color="bg-amber-100 text-amber-800" />
                          <ScoreBadge label="Splash" value={f.splash_factor} color="bg-purple-100 text-purple-800" />
                          <ScoreBadge
                            label="Legitimacy"
                            value={f.legitimacy_score}
                            color={
                              f.legitimacy_score >= 7
                                ? "bg-green-100 text-green-800"
                                : f.legitimacy_score >= 4
                                ? "bg-yellow-100 text-yellow-800"
                                : "bg-red-100 text-red-800"
                            }
                          />
                        </div>
                      </div>

                      <div className="mb-3">
                        <h3 className="text-sm font-semibold text-zinc-900 mb-1">{f.title}</h3>
                        <p className="text-sm text-zinc-700">{f.summary}</p>
                      </div>

                      <div className="flex items-center gap-2">
                        <FindingActions findingId={f.id} currentStatus={f.status} />
                        {f.document_ids.length > 0 && (
                          <LinkedDocs documentIds={f.document_ids} />
                        )}
                      </div>
                    </ClickableCard>
                  ))}
                </div>
              </section>
            );
          })}
        </div>
      )}
    </div>
  );
}
