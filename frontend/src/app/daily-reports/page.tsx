import Link from "next/link";
import { api } from "@/lib/api";

export const dynamic = "force-dynamic";

export default async function DailyReportsPage() {
  const reports = await api.listDailyReports();

  return (
    <div>
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-zinc-900">Daily Reports</h1>
        <p className="mt-1 text-sm text-zinc-500">
          Saved PDF overviews from multi-group report generation.
        </p>
      </div>

      {reports.length === 0 ? (
        <div className="rounded-lg border border-zinc-200 bg-white p-12 text-center">
          <p className="text-sm text-zinc-500">No daily reports yet. Generate one from Source Groups.</p>
        </div>
      ) : (
        <div className="grid gap-4">
          {reports.map((report) => (
            <Link
              key={report.id}
              href={`/daily-reports/${report.id}`}
              className="block rounded-lg border border-zinc-200 bg-white p-5 hover:border-zinc-400 transition-colors"
            >
              <div className="flex items-start justify-between gap-4">
                <div>
                  <h2 className="text-lg font-semibold text-zinc-900">{report.title}</h2>
                  <p className="mt-1 text-sm text-zinc-500">
                    {new Date(report.created_at).toLocaleString()}
                  </p>
                  {report.query && (
                    <p className="mt-2 text-sm text-zinc-700">
                      Focus query: <span className="font-medium">{report.query}</span>
                    </p>
                  )}
                  <p className="mt-2 text-xs text-zinc-500">
                    {report.source_group_names.join(", ")}
                  </p>
                </div>
                <div className="text-right text-sm text-zinc-600">
                  <div>{report.documents_analyzed} docs analyzed</div>
                  <div>{report.findings_created} findings</div>
                </div>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
