const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";
const API_ROOT = API_BASE.replace(/\/api\/v1$/, "");

export function apiAssetUrl(path: string): string {
  if (path.startsWith("http://") || path.startsWith("https://")) return path;
  return `${API_ROOT}${path}`;
}

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...options?.headers,
    },
  });
  if (!res.ok) {
    throw new Error(`API error: ${res.status} ${res.statusText}`);
  }
  if (res.status === 204) return undefined as T;
  return res.json();
}

export const api = {
  // Source Groups
  listSourceGroups: () => request<SourceGroup[]>("/source-groups"),
  getSourceGroup: (id: string) => request<SourceGroup>(`/source-groups/${id}`),
  createSourceGroup: (data: { name: string; description?: string }) =>
    request<SourceGroup>("/source-groups", { method: "POST", body: JSON.stringify(data) }),
  updateSourceGroup: (id: string, data: { name?: string; description?: string; is_active?: boolean }) =>
    request<SourceGroup>(`/source-groups/${id}`, { method: "PATCH", body: JSON.stringify(data) }),
  deleteSourceGroup: (id: string) =>
    request<void>(`/source-groups/${id}`, { method: "DELETE" }),
  syncSourceGroup: (id: string) =>
    request<SyncResult>(`/source-groups/${id}/sync`, { method: "POST" }),
  analyzeSourceGroup: (id: string, options?: { query?: string; ignoreHistory?: boolean }) =>
    request<AnalyzeResult>(`/source-groups/${id}/analyze`, {
      method: "POST",
      body: JSON.stringify({
        ...(options?.query ? { query: options.query } : {}),
        ...(options?.ignoreHistory ? { ignore_history: true } : {}),
      }),
    }),
  generateDailyReport: (data: {
    source_group_ids: string[];
    query?: string;
    ignore_history?: boolean;
    sync_first?: boolean;
  }) =>
    request<DailyReportResponse>("/source-groups/report", {
      method: "POST",
      body: JSON.stringify(data),
    }),
  listDailyReports: () => request<DailyReportListItem[]>("/daily-reports"),
  getDailyReport: (id: string) => request<DailyReportRead>(`/daily-reports/${id}`),

  // Sources
  listSources: (groupId?: string) =>
    request<Source[]>(`/sources${groupId ? `?source_group_id=${groupId}` : ""}`),
  getSource: (id: string) => request<Source>(`/sources/${id}`),
  createSource: (data: { source_group_id: string; name: string; source_type: string; config: Record<string, string> }) =>
    request<Source>("/sources", { method: "POST", body: JSON.stringify(data) }),
  updateSource: (id: string, data: { name?: string; source_type?: string; config?: Record<string, string>; is_active?: boolean }) =>
    request<Source>(`/sources/${id}`, { method: "PATCH", body: JSON.stringify(data) }),
  deleteSource: (id: string) =>
    request<void>(`/sources/${id}`, { method: "DELETE" }),
  syncSource: (id: string) =>
    request<SyncResult>(`/sources/${id}/sync`, { method: "POST" }),
  previewArxivQuery: (data: { query: string; query_mode?: string; categories?: string[]; limit?: number }) =>
    request<ArxivPreviewResponse>("/sources/arxiv/preview", { method: "POST", body: JSON.stringify(data) }),

  // Documents
  listDocuments: (params?: {
    source_id?: string;
    search?: string;
    after?: string;
    before?: string;
    limit?: number;
    offset?: number;
  }) => {
    const query = new URLSearchParams();
    if (params?.source_id) query.set("source_id", params.source_id);
    if (params?.search) query.set("search", params.search);
    if (params?.after) query.set("after", params.after);
    if (params?.before) query.set("before", params.before);
    if (params?.limit) query.set("limit", String(params.limit));
    if (params?.offset) query.set("offset", String(params.offset));
    const qs = query.toString();
    return request<DocumentListResponse>(`/documents${qs ? `?${qs}` : ""}`);
  },
  getDocument: (id: string) => request<Document>(`/documents/${id}`),
  refreshDocumentMetrics: (id: string) => request<Document>(`/documents/${id}/refresh`, { method: "POST" }),
  deleteDocument: (id: string) => request<void>(`/documents/${id}`, { method: "DELETE" }),
  documentStats: () => request<DocumentStats>("/documents/stats"),

  // Findings
  listFindings: (params?: { source_group_id?: string; status?: string; limit?: number }) => {
    const query = new URLSearchParams();
    if (params?.source_group_id) query.set("source_group_id", params.source_group_id);
    if (params?.status) query.set("status", params.status);
    if (params?.limit) query.set("limit", String(params.limit));
    const qs = query.toString();
    return request<Finding[]>(`/findings${qs ? `?${qs}` : ""}`);
  },
  updateFindingStatus: (id: string, status: string) =>
    request<Finding>(`/findings/${id}/status`, { method: "PATCH", body: JSON.stringify({ status }) }),
  toggleWatch: (id: string) =>
    request<{ manually_watched: boolean }>(`/findings/${id}/watch`, { method: "PATCH" }),
  listWatchedFindings: () => request<Finding[]>("/findings/watched/list"),
  enrichFinding: (id: string) =>
    request<{ added: number; total_docs: number }>(`/findings/${id}/enrich`, { method: "POST" }),
  pullMetrics: (id: string) =>
    request<FindingMetricPoint>(`/findings/${id}/pull-metrics`, { method: "POST" }),
  getFindingMetrics: (id: string) =>
    request<FindingMetricPoint[]>(`/findings/${id}/metrics`),

  // Agents
  listAgents: () => request<Agent[]>("/agents"),

  // Health
  health: () => request<{ status: string }>("/health"),
};

// Types
export interface SourceGroup {
  id: string;
  name: string;
  description: string | null;
  is_active: boolean;
  source_count: number;
  created_at: string;
  updated_at: string;
}

export interface Source {
  id: string;
  source_group_id: string;
  name: string;
  source_type: string;
  config: Record<string, string>;
  is_active: boolean;
  last_synced_at: string | null;
  sync_cursor: string | null;
  created_at: string;
  updated_at: string;
}

export interface Document {
  id: string;
  raw_item_id: string | null;
  source_id: string;
  document_type: string;
  title: string | null;
  content: string;
  author: string | null;
  url: string | null;
  published_at: string | null;
  metadata_: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export interface Finding {
  id: string;
  source_group_id: string;
  title: string;
  summary: string;
  importance: number;
  splash_factor: number;
  legitimacy_score: number;
  status: string;
  metadata_: Record<string, unknown>;
  created_at: string;
  updated_at: string;
  document_ids: string[];
  manually_watched: boolean;
  is_recent: boolean;
}

export interface Agent {
  id: string;
  source_group_id: string;
  name: string;
  status: string;
  last_run_at: string | null;
  config: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export interface FindingMetricPoint {
  timestamp: string;
  wes: number;
  reach: number;
  breakdown: {
    total_likes: number;
    total_retweets: number;
    total_quotes: number;
    total_replies: number;
    total_bookmarks: number;
  };
  doc_count: number;
}

export interface AnalyzeResult {
  findings_created: number;
  documents_analyzed: number;
  finding_ids: string[];
}

export interface DailyReportFinding {
  id: string;
  source_group_id: string;
  source_group_name: string;
  title: string;
  summary: string;
  importance: number;
  splash_factor: number;
  legitimacy_score: number;
  status: string;
  document_ids: string[];
  supporting_links: DailyReportLink[];
  metadata_: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export interface DailyReportLink {
  label: string;
  url: string;
  link_type: string;
}

export interface DailyReportGroupResult {
  source_group_id: string;
  source_group_name: string;
  new_raw_items: number;
  new_documents: number;
  documents_analyzed: number;
  findings_created: number;
  findings: DailyReportFinding[];
}

export interface DailyReportResponse {
  report_id: string;
  saved_report_id: string;
  saved_report_pdf_url: string;
  saved_report_txt_url: string;
  generated_at: string;
  query: string | null;
  sync_first: boolean;
  ignore_history: boolean;
  source_group_ids: string[];
  documents_analyzed: number;
  findings_created: number;
  summary_paragraphs: string[];
  key_links: DailyReportLink[];
  social_post_text: string;
  groups: DailyReportGroupResult[];
  top_findings: DailyReportFinding[];
}

export interface DailyReportListItem {
  id: string;
  title: string;
  pdf_filename: string;
  pdf_url: string;
  source_group_names: string[];
  query: string | null;
  documents_analyzed: number;
  findings_created: number;
  created_at: string;
}

export interface DailyReportRead {
  id: string;
  title: string;
  pdf_filename: string;
  pdf_url: string;
  txt_filename: string | null;
  txt_url: string | null;
  source_group_ids: string[];
  source_group_names: string[];
  query: string | null;
  sync_first: boolean;
  ignore_history: boolean;
  documents_analyzed: number;
  findings_created: number;
  summary_paragraphs: string[];
  key_links: DailyReportLink[];
  social_post_text: string | null;
  metadata_: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export interface SyncResult {
  new_raw_items: number;
  new_documents: number;
  sources_synced?: number;
}

export interface ArxivPreviewItem {
  id: string;
  title: string;
  summary: string;
  authors: string[];
  published: string | null;
  categories: string[];
  url: string | null;
  pdf_url: string | null;
}

export interface ArxivPreviewResponse {
  raw_query: string;
  query_mode: string;
  categories: string[];
  built_query: string;
  sort_by: string;
  items: ArxivPreviewItem[];
}

export interface DocumentListResponse {
  total: number;
  offset: number;
  limit: number;
  items: Document[];
}

export interface DocumentStats {
  total: number;
  by_type: Record<string, number>;
  by_source: Record<string, number>;
  by_group: Record<string, number>;
  unique_authors: number;
  oldest: string | null;
  newest: string | null;
}
