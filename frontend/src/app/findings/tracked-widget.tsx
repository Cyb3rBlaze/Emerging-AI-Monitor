"use client";

import { useState } from "react";
import Link from "next/link";
import type { Finding } from "@/lib/api";

function ScoreBadges({ f }: { f: Finding }) {
  return (
    <div className="flex items-center gap-1.5 shrink-0 ml-4">
      <span className="inline-block rounded bg-amber-100 text-amber-800 px-1.5 py-0.5 text-xs font-medium">
        Importance: {f.importance}
      </span>
      <span className="inline-block rounded bg-purple-100 text-purple-800 px-1.5 py-0.5 text-xs font-medium">
        Splash: {f.splash_factor}
      </span>
      <span className={`inline-block rounded px-1.5 py-0.5 text-xs font-medium ${f.legitimacy_score >= 7 ? "bg-green-100 text-green-800"
          : f.legitimacy_score >= 4 ? "bg-yellow-100 text-yellow-800"
            : "bg-red-100 text-red-800"
        }`}>
        Legit: {f.legitimacy_score}
      </span>
    </div>
  );
}

function CollapsibleSection({
  title,
  count,
  borderColor,
  bgColor,
  divideColor,
  defaultOpen,
  children,
}: {
  title: string;
  count: number;
  borderColor: string;
  bgColor: string;
  divideColor: string;
  defaultOpen: boolean;
  children: React.ReactNode;
}) {
  const [open, setOpen] = useState(defaultOpen);

  return (
    <div>
      <button
        onClick={() => setOpen(!open)}
        className="flex items-center gap-2 w-full text-left mb-2"
      >
        <span className={`text-xs transition-transform ${open ? "rotate-90" : ""}`}>
          &#9654;
        </span>
        <h2 className="text-sm font-semibold text-zinc-500 uppercase tracking-wider">
          {title} ({count})
        </h2>
      </button>
      {open && (
        <div className={`rounded-lg border ${borderColor} ${bgColor} divide-y ${divideColor}`}>
          {children}
        </div>
      )}
    </div>
  );
}

export function TrackedFindingsWidget({
  watchlisted,
  recentTracked,
}: {
  watchlisted: Finding[];
  recentTracked: Finding[];
}) {
  if (watchlisted.length === 0 && recentTracked.length === 0) return null;

  return (
    <div className="mb-8 animate-in space-y-4" style={{ animationDelay: "50ms" }}>
      {watchlisted.length > 0 && (
        <CollapsibleSection
          title="Watchlist"
          count={watchlisted.length}
          borderColor="border-amber-200"
          bgColor="bg-amber-50"
          divideColor="divide-amber-100"
          defaultOpen={true}
        >
          {watchlisted.map((f) => (
            <Link
              key={f.id}
              href={`/findings/${f.id}`}
              className="flex items-center justify-between px-4 py-2.5 hover:bg-amber-100/50 transition-colors"
            >
              <span className="text-sm font-medium text-zinc-900">{f.title}</span>
              <ScoreBadges f={f} />
            </Link>
          ))}
        </CollapsibleSection>
      )}

      {recentTracked.length > 0 && (
        <CollapsibleSection
          title="Auto-tracked Recent"
          count={recentTracked.length}
          borderColor="border-zinc-200"
          bgColor="bg-zinc-50"
          divideColor="divide-zinc-100"
          defaultOpen={false}
        >
          {recentTracked.map((f) => {
            const analyzedAt = f.metadata_?.analyzed_at as string | undefined;
            return (
              <Link
                key={f.id}
                href={`/findings/${f.id}`}
                className="flex items-center justify-between px-4 py-2.5 hover:bg-zinc-100/50 transition-colors"
              >
                <span className="text-sm text-zinc-700">{f.title}</span>
                <div className="flex items-center gap-3 shrink-0 ml-4">
                  {analyzedAt && (
                    <span className="text-xs text-zinc-400">
                      Last checked: {new Date(analyzedAt).toLocaleString()}
                    </span>
                  )}
                  <ScoreBadges f={f} />
                </div>
              </Link>
            );
          })}
        </CollapsibleSection>
      )}
    </div>
  );
}
