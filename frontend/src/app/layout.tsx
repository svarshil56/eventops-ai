import type { Metadata } from "next";
import { Inter } from "next/font/google";
import { DemoBanner } from "@/components/DemoBanner";
import { UploadManagerProvider } from "@/contexts/UploadManagerContext";
import "./globals.css";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
  display: "swap",
});

export const metadata: Metadata = {
  title: "EventOps AI — Event Operations Intelligence",
  description:
    "Precision event intelligence combining document-grounded RAG, read-only SQL metrics, and proactive registration capacity alerts.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className={inter.variable}>
      <body className="min-h-screen antialiased selection:bg-sky-500/30 selection:text-sky-100">
        <UploadManagerProvider>
          <DemoBanner />
          {children}
        </UploadManagerProvider>
      </body>
    </html>
  );
}
