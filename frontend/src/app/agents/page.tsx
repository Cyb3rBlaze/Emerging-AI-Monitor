import { api } from "@/lib/api";

export const dynamic = "force-dynamic";

export default async function AgentsPage() {
  const agents = await api.listAgents();

  return (
    <div>
      <h1 className="text-2xl font-bold text-zinc-900 mb-6 animate-in" style={{ animationDelay: "0ms" }}>Agents</h1>

      {agents.length === 0 ? (
        <p className="text-sm text-zinc-500 animate-in" style={{ animationDelay: "100ms" }}>No agents configured yet. Agents are auto-created per source group.</p>
      ) : (
        <table className="w-full text-sm animate-in" style={{ animationDelay: "100ms" }}>
          <thead>
            <tr className="border-b border-zinc-200 text-left text-zinc-500">
              <th className="pb-2 font-medium">Name</th>
              <th className="pb-2 font-medium">Status</th>
              <th className="pb-2 font-medium">Last Run</th>
            </tr>
          </thead>
          <tbody>
            {agents.map((a, i) => (
              <tr key={a.id} className="border-b border-zinc-100 animate-in" style={{ animationDelay: `${150 + i * 50}ms` }}>
                <td className="py-3 font-medium text-zinc-900">{a.name}</td>
                <td className="py-3">
                  <span className={`inline-block rounded px-1.5 py-0.5 text-xs font-medium ${
                    a.status === "running"
                      ? "bg-blue-100 text-blue-800"
                      : a.status === "error"
                      ? "bg-red-100 text-red-800"
                      : "bg-zinc-100 text-zinc-600"
                  }`}>
                    {a.status}
                  </span>
                </td>
                <td className="py-3 text-zinc-600">
                  {a.last_run_at
                    ? new Date(a.last_run_at).toLocaleString()
                    : "Never"}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
