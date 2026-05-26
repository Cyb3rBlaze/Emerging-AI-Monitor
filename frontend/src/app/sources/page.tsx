import { api } from "@/lib/api";
import { CreateSourceForm } from "./create-form";
import { SyncSourceButton } from "./sync-button";
import { DeleteSourceButton } from "./delete-button";
import { EditSourceButton } from "./edit-button";

export const dynamic = "force-dynamic";

function sourceConfigSummary(source: { source_type: string; config: Record<string, string> }) {
  const parts: string[] = [];
  if (source.source_type === "arxiv_query" && source.config.query) {
    parts.push(source.config.query_mode === "manual" ? "arXiv syntax" : "arXiv topic");
    parts.push(source.config.query);
    if (source.config.categories) {
      parts.push(source.config.categories);
    }
    return parts.join(" • ");
  }
  if (source.config.username) parts.push(`@${source.config.username}`);
  if (source.config.keywords) parts.push(source.config.keywords);
  if (source.source_type === "x_search" && source.config.query) parts.push(source.config.query);
  return parts.join(" + ") || "—";
}

function timeAgo(dateStr: string): string {
  const diff = Date.now() - new Date(dateStr).getTime();
  const mins = Math.floor(diff / 60000);
  if (mins < 60) return `${mins}m ago`;
  const hours = Math.floor(mins / 60);
  if (hours < 24) return `${hours}h ago`;
  const days = Math.floor(hours / 24);
  return `${days}d ago`;
}

export default async function SourcesPage() {
  const [sources, groups] = await Promise.all([
    api.listSources(),
    api.listSourceGroups(),
  ]);

  const groupMap = Object.fromEntries(groups.map((g) => [g.id, g.name]));

  return (
    <div>
      <div className="flex items-center justify-between mb-8 animate-in" style={{ animationDelay: "0ms" }}>
        <div>
          <h1 className="text-2xl font-bold text-zinc-900">Sources</h1>
          <p className="text-sm text-zinc-500 mt-1">{sources.length} source{sources.length !== 1 ? "s" : ""} across {groups.length} group{groups.length !== 1 ? "s" : ""}</p>
        </div>
        <CreateSourceForm groups={groups} />
      </div>

      {sources.length === 0 ? (
        <div className="rounded-lg border border-zinc-200 bg-white p-12 text-center animate-in" style={{ animationDelay: "100ms" }}>
          <p className="text-sm text-zinc-500">No sources yet. Add one to start monitoring.</p>
        </div>
      ) : (
        <div className="grid gap-3">
          {sources.map((s, i) => (
            <div
              key={s.id}
              className="rounded-lg border border-zinc-200 bg-white px-5 py-4 hover:border-zinc-300 transition-colors animate-in"
              style={{ animationDelay: `${100 + i * 40}ms` }}
            >
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3 min-w-0">
                  <div className="min-w-0">
                    <div className="flex items-center gap-2 mb-0.5">
                      <span className="font-medium text-zinc-900 truncate">{s.name}</span>
                      <span className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs font-medium shrink-0 ${
                        s.is_active ? "bg-green-50 text-green-700" : "bg-zinc-100 text-zinc-500"
                      }`}>
                        <span className={`w-1.5 h-1.5 rounded-full ${s.is_active ? "bg-green-500" : "bg-zinc-400"}`} />
                        {s.is_active ? "Active" : "Inactive"}
                      </span>
                    </div>
                    <div className="flex items-center gap-2 text-xs text-zinc-500">
                      <span className="font-mono bg-zinc-50 rounded px-1.5 py-0.5">{sourceConfigSummary(s)}</span>
                      <span className="text-zinc-300">|</span>
                      <span>{groupMap[s.source_group_id] || "—"}</span>
                      <span className="text-zinc-300">|</span>
                      <span>
                        {s.last_synced_at ? `Synced ${timeAgo(s.last_synced_at)}` : "Never synced"}
                      </span>
                    </div>
                  </div>
                </div>

                <div className="flex items-center gap-2 shrink-0 ml-4">
                  <EditSourceButton source={s} />
                  <SyncSourceButton sourceId={s.id} />
                  <DeleteSourceButton sourceId={s.id} />
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
