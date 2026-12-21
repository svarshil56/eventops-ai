import type { Metadata } from "next";
import { FestivalDashboard } from "@/components/FestivalDashboard";
import { isIndexable, SITE_DESCRIPTION, siteOrigin } from "@/lib/site";

export const metadata: Metadata = {
  title: { absolute: "SAARTHI — Your i.FEST Companion" },
  description: SITE_DESCRIPTION,
  robots: { index: isIndexable, follow: true, googleBot: { index: isIndexable, follow: true } },
  ...(siteOrigin ? { alternates: { canonical: siteOrigin } } : {}),
};

export default function HomePage() {
  const structuredData = siteOrigin
    ? { "@context": "https://schema.org", "@type": "WebSite", name: "SAARTHI", url: siteOrigin, description: SITE_DESCRIPTION }
    : null;
  return (
    <>
      {structuredData ? (
        <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(structuredData).replace(/</g, "\\u003c") }} />
      ) : null}
      <FestivalDashboard />
    </>
  );
}
