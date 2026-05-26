# GitHub Monitor Viewer

Simple Next.js viewer for repos stored in Postgres.

## Run locally

From `github_search`:

```bash
github-monitor db-init
github-monitor db-sync --date 2026-05-06 --stage enriched
```

From `github_search/web`:

```bash
npm install
npm run dev
```

Open `http://localhost:3000`.

The viewer and CLI read `DATABASE_URL` from `github_search/.env`, so point that at your existing Postgres server.
