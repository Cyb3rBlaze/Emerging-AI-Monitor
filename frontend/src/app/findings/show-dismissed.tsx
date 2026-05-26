"use client";

import { useRouter, useSearchParams } from "next/navigation";

export function ShowDismissed({ showing, count }: { showing: boolean; count: number }) {
  const router = useRouter();
  const searchParams = useSearchParams();

  function toggle() {
    const params = new URLSearchParams(searchParams.toString());
    if (showing) {
      params.delete("show_dismissed");
    } else {
      params.set("show_dismissed", "true");
    }
    router.push(`/findings?${params.toString()}`);
  }

  return (
    <button
      onClick={toggle}
      className="rounded-md border border-zinc-200 bg-white px-2.5 py-1.5 text-xs font-medium text-zinc-500 hover:bg-zinc-50 hover:border-zinc-300"
    >
      {showing ? "Hide dismissed" : `Show ${count} dismissed`}
    </button>
  );
}
