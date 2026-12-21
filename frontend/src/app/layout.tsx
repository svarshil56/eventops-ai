import { ClerkProvider } from "@clerk/nextjs";
import type { Metadata, Viewport } from "next";
import { Instrument_Serif, Inter } from "next/font/google";
import { ClerkAuthBridge } from "@/components/auth/ClerkAuthBridge";
import { DemoBanner } from "@/components/DemoBanner";
import { RouteProgressBar } from "@/components/layout/RouteProgressBar";
import { UploadManagerProvider } from "@/contexts/UploadManagerContext";
import { SITE_DESCRIPTION, SITE_NAME, siteOrigin } from "@/lib/site";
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
  metadataBase: new URL(siteOrigin ?? "http://localhost:3000"),
  applicationName: SITE_NAME,
  title: { default: "SAARTHI — Your i.FEST Companion", template: "%s | SAARTHI" },
  description: SITE_DESCRIPTION,
  icons: {
    icon: [{ url: "/saarthi-icon.png", sizes: "64x64", type: "image/png" }],
    apple: [{ url: "/saarthi-apple-icon.png", sizes: "180x180", type: "image/png" }],
  },
  robots: { index: false, follow: true },
  openGraph: {
    type: "website",
    siteName: SITE_NAME,
    title: "SAARTHI — Your i.FEST Companion",
    description: SITE_DESCRIPTION,
    ...(siteOrigin ? { url: siteOrigin } : {}),
    images: [{ url: "/branding/saarthi-social-card.png", width: 1200, height: 630, alt: "SAARTHI · Your i.FEST Companion" }],
  },
  twitter: {
    card: "summary_large_image",
    title: "SAARTHI — Your i.FEST Companion",
    description: SITE_DESCRIPTION,
    images: ["/branding/saarthi-social-card.png"],
  },
};

export const viewport: Viewport = { themeColor: "#0a0a0a" };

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
          colorForeground: "#E3DAC9",
          colorMutedForeground: "#D2D2D2",
          colorInput: "#0A0A0A",
          colorInputForeground: "#E3DAC9",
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
