import "./globals.css";
import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "GitHub Emerging Tech Monitor",
  description: "Repo viewer for the GitHub Emerging Tech Monitor",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
