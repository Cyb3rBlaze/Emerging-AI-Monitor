import Link from "next/link";
import { api, apiAssetUrl } from "@/lib/api";
import { notFound } from "next/navigation";

export const dynamic = "force-dynamic";

export default async function DailyReportDetailPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;

  let report;
  try {
    report = await api.getDailyReport(id);
  } catch {
    notFound();
  }

  if (!report) notFound();

  const pdfUrl = apiAssetUrl(report.pdf_url);
  const txtUrl = report.txt_url ? apiAssetUrl(report.txt_url) : null;

  return (
    <div>
      <Link href="/daily-reports" className="mb-4 inline-block text-sm text-blue-600 hover:underline">
        &larr; Back to Daily Reports
      </Link>

      <div className="mb-6 flex items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-zinc-900">{report.title}</h1>
          <p className="mt-1 text-sm text-zinc-500">
            {new Date(report.created_at).toLocaleString()}
          </p>
          <p className="mt-2 text-sm text-zinc-700">
            {report.documents_analyzed} docs analyzed, {report.findings_created} findings
          </p>
          {report.query && (
            <p className="mt-2 text-sm text-zinc-700">
              Focus query: <span className="font-medium">{report.query}</span>
            </p>
          )}
          <p className="mt-2 text-xs text-zinc-500">{report.source_group_names.join(", ")}</p>
        </div>
        <div className="flex items-center gap-3">
          {txtUrl && (
            <a
              href={txtUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="rounded-md border border-zinc-300 px-3 py-2 text-sm text-zinc-700 hover:bg-zinc-100"
            >
              Open TXT
            </a>
          )}
          <a
            href={pdfUrl}
            target="_blank"
            rel="noopener noreferrer"
            className="rounded-md border border-zinc-300 px-3 py-2 text-sm text-zinc-700 hover:bg-zinc-100"
          >
            Open PDF
          </a>
        </div>
      </div>

      {report.summary_paragraphs.length > 0 && (
        <section className="mb-6 rounded-xl border border-zinc-200 bg-white p-5">
          <h2 className="text-lg font-semibold text-zinc-900">Summary</h2>
          <div className="mt-3 space-y-3 text-sm leading-6 text-zinc-700">
            {report.summary_paragraphs.map((paragraph) => (
              <p key={paragraph}>{paragraph}</p>
            ))}
          </div>
          {report.key_links.length > 0 && (
            <div className="mt-4 flex flex-wrap gap-2">
              {report.key_links.map((link) => (
                <a
                  key={`${link.url}-${link.label}`}
                  href={link.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="rounded-full border border-blue-200 bg-blue-50 px-3 py-1 text-xs font-medium text-blue-700 hover:bg-blue-100"
                >
                  {link.label}
                </a>
              ))}
            </div>
          )}
        </section>
      )}

      {report.social_post_text && (
        <section className="mb-6 rounded-xl border border-zinc-200 bg-white p-5">
          <div className="flex items-center justify-between gap-4">
            <h2 className="text-lg font-semibold text-zinc-900">Social Copy</h2>
            {txtUrl && (
              <a
                href={txtUrl}
                target="_blank"
                rel="noopener noreferrer"
                className="text-sm text-blue-600 hover:underline"
              >
                Open raw TXT
              </a>
            )}
          </div>
          <pre className="mt-3 overflow-x-auto whitespace-pre-wrap rounded-lg bg-zinc-50 p-4 text-sm leading-6 text-zinc-800">
            {report.social_post_text}
          </pre>
        </section>
      )}

      <div className="rounded-xl border border-zinc-200 bg-white p-2">
        <iframe
          src={pdfUrl}
          title={report.title}
          className="h-[80vh] w-full rounded-lg"
        />
      </div>
    </div>
  );
}
