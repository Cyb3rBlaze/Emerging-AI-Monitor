"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const navItems = [
  { href: "/", label: "Dashboard" },
  { href: "/source-groups", label: "Source Groups" },
  { href: "/sources", label: "Sources" },
  { href: "/documents", label: "Documents" },
  { href: "/findings", label: "Findings" },
  { href: "/daily-reports", label: "Daily Reports" },
  { href: "/agents", label: "Agents" },
];

export default function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="w-56 shrink-0 border-r border-zinc-200 bg-zinc-50 min-h-screen p-4">
      <div className="mb-8">
        <h1 className="text-lg font-semibold text-zinc-900">AI Monitor</h1>
        <p className="text-xs text-zinc-500">Emerging Tech Radar</p>
      </div>
      <nav className="space-y-1">
        {navItems.map((item) => {
          const isActive =
            item.href === "/"
              ? pathname === "/"
              : pathname.startsWith(item.href);
          return (
            <Link
              key={item.href}
              href={item.href}
              className={`block rounded-md px-3 py-2 text-sm font-medium transition-colors ${
                isActive
                  ? "bg-zinc-900 text-white"
                  : "text-zinc-700 hover:bg-zinc-200"
              }`}
            >
              {item.label}
            </Link>
          );
        })}
      </nav>
    </aside>
  );
}
