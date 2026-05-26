import { NextRequest, NextResponse } from "next/server";
import { getPool } from "../../../lib/db";

export async function GET(request: NextRequest) {
  const search = request.nextUrl.searchParams.get("q")?.trim() ?? "";
  const recommendation = request.nextUrl.searchParams.get("recommendation")?.trim() ?? "";
  const category = request.nextUrl.searchParams.get("category")?.trim() ?? "";

  const params: unknown[] = [];
  const where: string[] = [];

  if (search) {
    params.push(`%${search}%`);
    where.push(`(full_name ILIKE $${params.length} OR description ILIKE $${params.length})`);
  }
  if (recommendation) {
    params.push(recommendation);
    where.push(`recommendation = $${params.length}`);
  }
  if (category) {
    params.push(category);
    where.push(`category = $${params.length}`);
  }

  const query = `
    SELECT
      full_name,
      html_url,
      description,
      primary_language,
      license,
      stars,
      forks,
      open_issues,
      pushed_at,
      last_seen_at,
      query_lanes,
      topics,
      initial_score,
      substance_score,
      final_score,
      recommendation,
      category,
      is_rejected,
      synced_at
    FROM repos
    ${where.length ? `WHERE ${where.join(" AND ")}` : ""}
    ORDER BY final_score DESC NULLS LAST, substance_score DESC NULLS LAST, initial_score DESC
    LIMIT 500
  `;

  const result = await getPool().query(query, params);
  return NextResponse.json({ repos: result.rows });
}
