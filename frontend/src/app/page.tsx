import { api } from "@/lib/api";
import Link from "next/link";

export const dynamic = "force-dynamic";

export default async function DashboardPage() {
  const [groups, sources, docResponse, allNewFindings, agents] = await Promise.all([
    api.listSourceGroups(),
    api.listSources(),
    api.listDocuments({ limit: 10 }),
    api.listFindings({ limit: 200, status: "new" }),
    api.listAgents(),
  ]);

  const documents = docResponse.items;
  const findings = [...allNewFindings]
    .sort((a, b) => {
      const scoreA = a.importance * 3 + a.splash_factor * 2 + a.legitimacy_score * 2;
      const scoreB = b.importance * 3 + b.splash_factor * 2 + b.legitimacy_score * 2;
      return scoreB - scoreA;
    })
    .slice(0, 10);

  const stats = [
    { label: "Source Groups", value: groups.length, href: "/source-groups" },
    { label: "Sources", value: sources.length, href: "/sources" },
    { label: "Documents", value: docResponse.total, href: "/documents" },
    { label: "New Findings", value: allNewFindings.length, href: "/findings" },
    { label: "Agents", value: agents.length, href: "/agents" },
  ];

  return (
    <div>
      <h1
        className="text-2xl font-bold text-zinc-900 mb-6 animate-in"
        style={{ animationDelay: "0ms" }}
      >
        Dashboard
      </h1>

      <div className="grid grid-cols-2 md:grid-cols-5 gap-4 mb-8">
        {stats.map((s, i) => (
          <Link
            key={s.label}
            href={s.href}
            className="animate-in rounded-lg border border-zinc-200 bg-white p-4 hover:border-zinc-400 transition-colors"
            style={{ animationDelay: `${50 + i * 60}ms` }}
          >
            <p className="text-2xl font-bold text-zinc-900">{s.value}</p>
            <p className="text-sm text-zinc-500">{s.label}</p>
          </Link>
        ))}
      </div>

      <div className="grid md:grid-cols-2 gap-8">
        <section className="animate-in" style={{ animationDelay: "350ms" }}>
          <h2 className="text-lg font-semibold text-zinc-900 mb-3">
            Recent Documents <span className="text-sm font-normal text-zinc-500">(top {documents.length})</span>
          </h2>
          {documents.length === 0 ? (
            <p className="text-sm text-zinc-500">No documents yet. Sync a source to get started.</p>
          ) : (
            <div className="space-y-2">
              {documents.map((doc, i) => (
                <Link
                  key={doc.id}
                  href={`/documents/${doc.id}`}
                  className="animate-in block rounded border border-zinc-200 bg-white p-3 hover:border-zinc-400 transition-colors"
                  style={{ animationDelay: `${400 + i * 40}ms` }}
                >
                  <p className="text-sm text-zinc-900 line-clamp-2">{doc.content}</p>
                  <div className="flex gap-3 mt-1 text-xs text-zinc-500">
                    <span>{doc.author}</span>
                    <span>{doc.document_type}</span>
                    {doc.published_at && (
                      <span>{new Date(doc.published_at).toLocaleDateString()}</span>
                    )}
                  </div>
                </Link>
              ))}
            </div>
          )}
        </section>

        <section className="animate-in" style={{ animationDelay: "350ms" }}>
          <h2 className="text-lg font-semibold text-zinc-900 mb-3">
            New Findings <span className="text-sm font-normal text-zinc-500">(top {findings.length})</span>
          </h2>
          {findings.length === 0 ? (
            <p className="text-sm text-zinc-500">No findings yet.</p>
          ) : (
            <div className="space-y-2">
              {findings.map((f, i) => (
                <Link
                  key={f.id}
                  href={`/findings/${f.id}`}
                  className="animate-in block rounded border border-zinc-200 bg-white p-3 hover:border-zinc-400 transition-colors"
                  style={{ animationDelay: `${400 + i * 40}ms` }}
                >
                  <div className="flex items-center gap-1.5 mb-1 flex-wrap">
                    <span className="inline-block rounded bg-amber-100 text-amber-800 px-1.5 py-0.5 text-xs font-medium">Importance: {f.importance}</span>
                    <span className="inline-block rounded bg-purple-100 text-purple-800 px-1.5 py-0.5 text-xs font-medium">Splash: {f.splash_factor}</span>
                    <span className={`inline-block rounded px-1.5 py-0.5 text-xs font-medium ${f.legitimacy_score >= 7 ? "bg-green-100 text-green-800" : f.legitimacy_score >= 4 ? "bg-yellow-100 text-yellow-800" : "bg-red-100 text-red-800"
                      }`}>Legit: {f.legitimacy_score}</span>
                    <span className="text-sm font-medium text-zinc-900">{f.title}</span>
                  </div>
                  <p className="text-xs text-zinc-600 line-clamp-2">{f.summary}</p>
                </Link>
              ))}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
