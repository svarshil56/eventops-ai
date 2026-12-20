import type { Metadata } from "next";
import { Instrument_Serif, Inter } from "next/font/google";
import { DemoBanner } from "@/components/DemoBanner";
import { UploadManagerProvider } from "@/contexts/UploadManagerContext";
import "./globals.css";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
  display: "swap",
});

const instrumentSerif = Instrument_Serif({
  subsets: ["latin"],
  weight: "400",
  style: ["normal", "italic"],
  variable: "--font-instrument-serif",
  display: "swap",
});

export const metadata: Metadata = {
  title: "EventOps AI — Event Operations Intelligence",
  description:
    "Editorial event intelligence combining document-grounded RAG, read-only SQL metrics, and proactive registration capacity alerts.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className={`${inter.variable} ${instrumentSerif.variable}`}>
      <body className="min-h-screen antialiased selection:bg-[#c84b31]/20 selection:text-[#171614]">
        <UploadManagerProvider>
          <DemoBanner />
          {children}
        </UploadManagerProvider>
      </body>
    </html>
  );
}
