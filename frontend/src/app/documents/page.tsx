import { api } from "@/lib/api";
import { DocumentList } from "./document-list";

export const dynamic = "force-dynamic";

export default async function DocumentsPage() {
  const [stats, sources] = await Promise.all([
    api.documentStats(),
    api.listSources(),
  ]);

  return (
    <div>
      <h1 className="text-2xl font-bold text-zinc-900 mb-6 animate-in" style={{ animationDelay: "0ms" }}>Documents</h1>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
        {[
          { label: "Total Documents", value: stats.total, big: true },
          { label: "Unique Authors", value: stats.unique_authors, big: true },
          { label: "Oldest", value: stats.oldest ? new Date(stats.oldest).toLocaleDateString() : "—", big: false },
          { label: "Newest", value: stats.newest ? new Date(stats.newest).toLocaleDateString() : "—", big: false },
        ].map((card, i) => (
          <div
            key={card.label}
            className="rounded-lg border border-zinc-200 bg-white p-4 animate-in"
            style={{ animationDelay: `${50 + i * 60}ms` }}
          >
            <p className={`${card.big ? "text-2xl" : "text-sm"} font-bold text-zinc-900`}>{card.value}</p>
            <p className="text-sm text-zinc-500">{card.label}</p>
          </div>
        ))}
      </div>

      <div className="grid md:grid-cols-2 gap-4 mb-8">
        <div className="rounded-lg border border-zinc-200 bg-white p-4 animate-in" style={{ animationDelay: "300ms" }}>
          <h3 className="text-sm font-semibold text-zinc-700 mb-2">By Source Group</h3>
          {Object.entries(stats.by_group).map(([name, count]) => (
            <div key={name} className="flex justify-between py-1 text-sm">
              <span className="text-zinc-600">{name}</span>
              <span className="font-medium text-zinc-900">{count}</span>
            </div>
          ))}
        </div>
        <div className="rounded-lg border border-zinc-200 bg-white p-4 animate-in" style={{ animationDelay: "350ms" }}>
          <h3 className="text-sm font-semibold text-zinc-700 mb-2">By Source</h3>
          {Object.entries(stats.by_source).map(([name, count]) => (
            <div key={name} className="flex justify-between py-1 text-sm">
              <span className="text-zinc-600">{name}</span>
              <span className="font-medium text-zinc-900">{count}</span>
            </div>
          ))}
        </div>
      </div>

      <div className="animate-in" style={{ animationDelay: "400ms" }}>
        <DocumentList sources={sources} />
      </div>
    </div>
  );
}
