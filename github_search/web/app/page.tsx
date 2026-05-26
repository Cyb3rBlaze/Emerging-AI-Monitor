"use client";

import { useEffect, useMemo, useState } from "react";

type Repo = {
  full_name: string;
  html_url: string;
  description: string | null;
  primary_language: string | null;
  license: string | null;
  stars: number;
  forks: number;
  open_issues: number;
  pushed_at: string | null;
  query_lanes: string[] | null;
  topics: string[] | null;
  initial_score: number;
  substance_score: number | null;
  final_score: number | null;
  recommendation: string | null;
  category: string | null;
  is_rejected: boolean;
  synced_at: string;
};

export default function Home() {
  const [repos, setRepos] = useState<Repo[]>([]);
  const [query, setQuery] = useState("");
  const [recommendation, setRecommendation] = useState("");
  const [category, setCategory] = useState("");
  const [loading, setLoading] = useState(true);
  const [syncing, setSyncing] = useState(false);
  const [status, setStatus] = useState("");

  async function loadRepos() {
    setLoading(true);
    const params = new URLSearchParams();
    if (query) params.set("q", query);
    if (recommendation) params.set("recommendation", recommendation);
    if (category) params.set("category", category);
    const response = await fetch(`/api/repos?${params.toString()}`);
    const data = await response.json();
    setRepos(data.repos ?? []);
    setLoading(false);
  }

  useEffect(() => {
    const handle = setTimeout(() => {
      loadRepos().catch((error) => {
        setStatus(error.message);
        setLoading(false);
      });
    }, 150);
    return () => clearTimeout(handle);
  }, [query, recommendation, category]);

  async function resync() {
    setSyncing(true);
    setStatus("Resyncing from GitHub...");
    const response = await fetch("/api/resync", { method: "POST" });
    const data = await response.json();
    setStatus(data.ok ? `Resync complete for ${data.date}` : `Resync failed at ${data.step}\n${data.log}`);
    setSyncing(false);
    await loadRepos();
  }

  const categories = useMemo(
    () => Array.from(new Set(repos.map((repo) => repo.category).filter(Boolean))).sort() as string[],
    [repos],
  );

  return (
    <main className="page">
      <div className="shell">
        <div className="topbar">
          <div>
            <h1 className="title">GitHub Emerging Tech Monitor</h1>
            <p className="subtitle">{loading ? "Loading repos..." : `${repos.length} repos shown`}</p>
          </div>
          <div className="actions">
            <button className="button secondary" onClick={loadRepos} disabled={loading || syncing}>
              Refresh
            </button>
            <button className="button" onClick={resync} disabled={syncing}>
              {syncing ? "Syncing..." : "Resync from GitHub"}
            </button>
          </div>
        </div>

        <div className="filters">
          <input
            className="input"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Search repo or description"
          />
          <select className="select" value={recommendation} onChange={(event) => setRecommendation(event.target.value)}>
            <option value="">All recommendations</option>
            <option value="adopt">Adopt</option>
            <option value="experiment">Experiment</option>
            <option value="watch">Watch</option>
            <option value="ignore">Ignore</option>
          </select>
          <select className="select" value={category} onChange={(event) => setCategory(event.target.value)}>
            <option value="">All categories</option>
            {categories.map((item) => (
              <option key={item} value={item}>
                {item}
              </option>
            ))}
          </select>
        </div>

        <div className="tableWrap">
          <table className="repoTable">
            <thead>
              <tr>
                <th>Repo</th>
                <th>Recommendation</th>
                <th>Scores</th>
                <th>Stats</th>
                <th>Category</th>
                <th>Language</th>
                <th>Pushed</th>
                <th>Description</th>
              </tr>
            </thead>
            <tbody>
              {repos.map((repo) => (
                <tr key={repo.full_name}>
                  <td>
                    <a className="repoName" href={repo.html_url} target="_blank">
                      {repo.full_name}
                    </a>
                    <div className="muted">{(repo.query_lanes ?? []).join(", ")}</div>
                  </td>
                  <td>
                    <span className={`pill ${repo.is_rejected ? "danger" : ""}`}>
                      {repo.is_rejected ? "rejected" : repo.recommendation ?? "unreviewed"}
                    </span>
                  </td>
                  <td>
                    <div>Final: {fmt(repo.final_score)}</div>
                    <div>Substance: {fmt(repo.substance_score)}</div>
                    <div>Initial: {fmt(repo.initial_score)}</div>
                  </td>
                  <td>
                    <div>{repo.stars.toLocaleString()} stars</div>
                    <div>{repo.forks.toLocaleString()} forks</div>
                    <div>{repo.open_issues.toLocaleString()} issues</div>
                  </td>
                  <td>{repo.category ?? "unknown"}</td>
                  <td>
                    <div>{repo.primary_language ?? "unknown"}</div>
                    <div className="muted">{repo.license ?? "no license"}</div>
                  </td>
                  <td>{repo.pushed_at ? new Date(repo.pushed_at).toLocaleDateString() : "unknown"}</td>
                  <td>{repo.description ?? "No description"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {status && <p className="status">{status}</p>}
      </div>
    </main>
  );
}

function fmt(value: number | null) {
  return value === null || value === undefined ? "-" : Number(value).toFixed(1);
}
