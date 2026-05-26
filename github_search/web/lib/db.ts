import { Pool } from "pg";
import fs from "fs";
import path from "path";

declare global {
  var githubMonitorPool: Pool | undefined;
}

export function getPool() {
  loadParentDotenv();
  const connectionString =
    process.env.DATABASE_URL || "postgresql://github_monitor:github_monitor@localhost:5432/github_monitor";

  if (!global.githubMonitorPool) {
    global.githubMonitorPool = new Pool({ connectionString });
  }

  return global.githubMonitorPool;
}

function loadParentDotenv() {
  const envPath = path.resolve(process.cwd(), "..", ".env");
  if (!fs.existsSync(envPath)) return;

  for (const rawLine of fs.readFileSync(envPath, "utf8").split(/\r?\n/)) {
    const line = rawLine.trim();
    if (!line || line.startsWith("#") || !line.includes("=")) continue;
    const [key, ...rest] = line.split("=");
    if (!key || process.env[key]) continue;
    process.env[key] = cleanValue(rest.join("=").trim());
  }
}

function cleanValue(value: string) {
  if (
    value.length >= 2 &&
    ((value.startsWith('"') && value.endsWith('"')) || (value.startsWith("'") && value.endsWith("'")))
  ) {
    return value.slice(1, -1);
  }
  return value;
}
