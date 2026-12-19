import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "EventOps AI",
  description:
    "AI-powered event intelligence layer for document-grounded RAG, live SQL metrics, and proactive alerts.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="min-h-screen antialiased">{children}</body>
    </html>
  );
}
