import { ClerkProvider } from "@clerk/nextjs";
import type { Metadata } from "next";
import { Instrument_Serif, Inter } from "next/font/google";
import { ClerkAuthBridge } from "@/components/auth/ClerkAuthBridge";
import { DemoBanner } from "@/components/DemoBanner";
import { LandingSplash } from "@/components/layout/LandingSplash";
import { RouteProgressBar } from "@/components/layout/RouteProgressBar";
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
  const clerkEnabled =
    process.env.NEXT_PUBLIC_DEMO_MODE !== "true" &&
    Boolean(process.env.NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY);

  const shell = (
    <html lang="en" className={`${inter.variable} ${instrumentSerif.variable}`}>
      <body className="min-h-screen antialiased selection:bg-[#d48374]/25 selection:text-[#f4eff8]">
        <LandingSplash />
        <RouteProgressBar />
        {clerkEnabled ? <ClerkAuthBridge /> : null}
        <UploadManagerProvider>
          <DemoBanner />
          {children}
        </UploadManagerProvider>
      </body>
    </html>
  );

  return clerkEnabled ? <ClerkProvider>{shell}</ClerkProvider> : shell;
}
