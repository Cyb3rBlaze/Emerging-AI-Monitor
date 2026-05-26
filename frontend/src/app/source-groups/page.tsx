import { api } from "@/lib/api";
import Link from "next/link";
import { CreateSourceGroupForm } from "./create-form";
import { SyncGroupButton } from "./sync-button";
import { DeleteGroupButton } from "./delete-button";
import { EditGroupButton } from "./edit-button";
import { AnalyzeGroupButton } from "./analyze-button";
import { GenerateReportButton } from "./report-button";

export const dynamic = "force-dynamic";

export default async function SourceGroupsPage() {
  const groups = await api.listSourceGroups();

  return (
    <div>
      <div className="flex items-center justify-between mb-8 animate-in" style={{ animationDelay: "0ms" }}>
        <div>
          <h1 className="text-2xl font-bold text-zinc-900">Source Groups</h1>
          <p className="text-sm text-zinc-500 mt-1">Organize sources into monitoring niches</p>
        </div>
        <CreateSourceGroupForm />
      </div>

      <div className="mb-8 animate-in" style={{ animationDelay: "50ms" }}>
        <GenerateReportButton groups={groups} />
      </div>

      {groups.length === 0 ? (
        <div className="rounded-lg border border-zinc-200 bg-white p-12 text-center animate-in" style={{ animationDelay: "100ms" }}>
          <p className="text-sm text-zinc-500">No source groups yet. Create one to get started.</p>
        </div>
      ) : (
        <div className="grid gap-4">
          {groups.map((g, i) => (
            <div
              key={g.id}
              className="rounded-lg border border-zinc-200 bg-white p-5 hover:border-zinc-300 transition-colors animate-in"
              style={{ animationDelay: `${100 + i * 50}ms` }}
            >
              <div className="flex items-start justify-between mb-3">
                <div>
                  <div className="flex items-center gap-2.5 mb-1">
                    <Link href={`/source-groups/${g.id}`} className="text-base font-semibold text-zinc-900 hover:underline">
                      {g.name}
                    </Link>
                    <span className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs font-medium ${
                      g.is_active ? "bg-green-50 text-green-700" : "bg-zinc-100 text-zinc-500"
                    }`}>
                      <span className={`w-1.5 h-1.5 rounded-full ${g.is_active ? "bg-green-500" : "bg-zinc-400"}`} />
                      {g.is_active ? "Active" : "Inactive"}
                    </span>
                  </div>
                  <p className="text-sm text-zinc-500">{g.description || "No description"}</p>
                </div>
                <div className="flex items-center gap-1 rounded-lg bg-zinc-50 px-3 py-1.5">
                  <span className="text-lg font-bold text-zinc-900">{g.source_count}</span>
                  <span className="text-xs text-zinc-500">source{g.source_count !== 1 ? "s" : ""}</span>
                </div>
              </div>

              <div className="flex items-center gap-2 pt-3 border-t border-zinc-100">
                <EditGroupButton group={g} />
                <SyncGroupButton groupId={g.id} />
                <AnalyzeGroupButton groupId={g.id} />
                <span className="ml-auto">
                  <DeleteGroupButton groupId={g.id} name={g.name} />
                </span>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
