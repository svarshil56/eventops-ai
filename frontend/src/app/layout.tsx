import { ClerkProvider } from "@clerk/nextjs";
import type { Metadata } from "next";
import { Instrument_Serif, Inter } from "next/font/google";
import { ClerkAuthBridge } from "@/components/auth/ClerkAuthBridge";
import { DemoBanner } from "@/components/DemoBanner";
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
    "A clear operations workspace for event knowledge, live registration intelligence, and capacity alerts.",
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
      <body className="min-h-screen antialiased selection:bg-[#FB3640]/25 selection:text-[#E3DAC9]">
        <RouteProgressBar />
        {clerkEnabled ? <ClerkAuthBridge /> : null}
        <UploadManagerProvider>
          <DemoBanner />
          {children}
        </UploadManagerProvider>
      </body>
    </html>
  );

  return clerkEnabled ? (
    <ClerkProvider
      appearance={{
        variables: {
          colorPrimary: "#FB3640",
          colorBackground: "#1B1B1B",
          colorText: "#E3DAC9",
          colorTextSecondary: "#D2D2D2",
          colorInputBackground: "#000F08",
          colorInputText: "#E3DAC9",
          borderRadius: "0.75rem",
        },
      }}
    >
      {shell}
    </ClerkProvider>
  ) : (
    shell
  );
}
