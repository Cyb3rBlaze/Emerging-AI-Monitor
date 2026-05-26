import { spawn } from "child_process";
import { NextResponse } from "next/server";
import path from "path";

export async function POST() {
  const root = path.resolve(process.cwd(), "..");
  const today = new Date().toISOString().slice(0, 10);

  const collect = await run("github-monitor", ["collect", "--date", today], root);
  if (collect.code !== 0) {
    return NextResponse.json({ ok: false, step: "collect", log: collect.output }, { status: 500 });
  }

  const sync = await run("github-monitor", ["db-sync", "--date", today, "--stage", "candidates"], root);
  if (sync.code !== 0) {
    return NextResponse.json({ ok: false, step: "db-sync", log: sync.output }, { status: 500 });
  }

  return NextResponse.json({ ok: true, date: today, log: `${collect.output}\n${sync.output}` });
}

function run(command: string, args: string[], cwd: string): Promise<{ code: number; output: string }> {
  return new Promise((resolve) => {
    const child = spawn(command, args, {
      cwd,
      env: process.env,
      shell: false,
    });
    let output = "";
    child.stdout.on("data", (chunk) => {
      output += chunk.toString();
    });
    child.stderr.on("data", (chunk) => {
      output += chunk.toString();
    });
    child.on("close", (code) => resolve({ code: code ?? 1, output }));
    child.on("error", (error) => resolve({ code: 1, output: error.message }));
  });
}
