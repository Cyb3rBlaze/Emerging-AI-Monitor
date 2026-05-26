"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { api, type SourceGroup } from "@/lib/api";

export function EditGroupButton({ group }: { group: SourceGroup }) {
  const [editing, setEditing] = useState(false);
  const [name, setName] = useState(group.name);
  const [description, setDescription] = useState(group.description || "");
  const [loading, setLoading] = useState(false);
  const router = useRouter();

  async function handleSave() {
    setLoading(true);
    try {
      await api.updateSourceGroup(group.id, {
        name,
        description: description || undefined,
      });
      setEditing(false);
      router.refresh();
    } finally {
      setLoading(false);
    }
  }

  if (!editing) {
    return (
      <button
        onClick={() => setEditing(true)}
        className="rounded-md border border-zinc-200 bg-white px-2.5 py-1.5 text-xs font-medium text-zinc-700 hover:bg-zinc-50 hover:border-zinc-300"
      >
        Edit
      </button>
    );
  }

  return (
    <div className="flex items-center gap-2 flex-wrap">
      <input
        value={name}
        onChange={(e) => setName(e.target.value)}
        autoFocus
        className="rounded-md border border-zinc-300 px-2.5 py-1.5 text-xs w-32 focus:outline-none focus:ring-2 focus:ring-blue-100 focus:border-blue-400"
      />
      <input
        value={description}
        onChange={(e) => setDescription(e.target.value)}
        placeholder="Description"
        className="rounded-md border border-zinc-300 px-2.5 py-1.5 text-xs w-40 focus:outline-none focus:ring-2 focus:ring-blue-100 focus:border-blue-400"
      />
      <button
        onClick={handleSave}
        disabled={loading || !name.trim()}
        className="rounded-md bg-blue-600 px-2.5 py-1.5 text-xs font-medium text-white hover:bg-blue-700 disabled:opacity-50"
      >
        {loading ? "Saving..." : "Save"}
      </button>
      <button
        onClick={() => { setEditing(false); setName(group.name); setDescription(group.description || ""); }}
        className="rounded-md border border-zinc-200 px-2.5 py-1.5 text-xs text-zinc-500 hover:bg-zinc-50"
      >
        Cancel
      </button>
    </div>
  );
}
