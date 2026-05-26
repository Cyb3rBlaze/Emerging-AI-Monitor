"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api";

export function DeleteGroupButton({ groupId, name }: { groupId: string; name: string }) {
  const [loading, setLoading] = useState(false);
  const router = useRouter();

  async function handleDelete() {
    if (!confirm(`Delete "${name}"? This will not remove associated documents.`)) return;
    setLoading(true);
    try {
      await api.deleteSourceGroup(groupId);
      router.refresh();
    } finally {
      setLoading(false);
    }
  }

  return (
    <button
      onClick={handleDelete}
      disabled={loading}
      className="rounded-md border border-red-200 bg-white px-2.5 py-1.5 text-xs font-medium text-red-600 hover:bg-red-50 hover:border-red-300 disabled:opacity-50"
    >
      {loading ? "..." : "Delete"}
    </button>
  );
}
