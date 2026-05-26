"use client";

import { useRouter } from "next/navigation";

export function ClickableCard({
  href,
  className,
  style,
  children,
}: {
  href: string;
  className?: string;
  style?: React.CSSProperties;
  children: React.ReactNode;
}) {
  const router = useRouter();

  function handleClick(e: React.MouseEvent) {
    // Don't navigate if clicking on an interactive element
    const target = e.target as HTMLElement;
    if (target.closest("a, button, [role='button'], input, select, textarea")) {
      return;
    }
    router.push(href);
  }

  return (
    <div
      className={`card-link ${className || ""}`}
      style={style}
      onClick={handleClick}
    >
      {children}
    </div>
  );
}
