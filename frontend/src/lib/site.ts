export const SITE_NAME = "SAARTHI";
export const SITE_DESCRIPTION =
  "Discover the story and vision of i.FEST 2026 Astral Continuum with SAARTHI, your i.FEST companion.";

function readSiteOrigin(): string | undefined {
  const vercelHost =
    process.env.VERCEL_ENV === "production"
      ? process.env.VERCEL_PROJECT_PRODUCTION_URL || process.env.VERCEL_URL
      : process.env.VERCEL_URL;
  const value =
    process.env.SITE_URL ||
    (vercelHost ? `https://${vercelHost}` : undefined);
  if (!value) return undefined;
  try {
    const url = new URL(value);
    if (!["https:", "http:"].includes(url.protocol) || url.username || url.password) return undefined;
    return url.origin;
  } catch {
    return undefined;
  }
}

export const siteOrigin = readSiteOrigin();
export const isIndexable = (() => {
  if (process.env.SAARTHI_NOINDEX === "1") return false;
  if (process.env.VERCEL_ENV && process.env.VERCEL_ENV !== "production") return false;
  if (!siteOrigin || process.env.NODE_ENV !== "production") return false;
  const url = new URL(siteOrigin);
  return url.protocol === "https:" && !/^(localhost|127\.|0\.0\.0\.0|\[::1\])/.test(url.hostname)
    && !/\.(local|test|invalid)$/.test(url.hostname);
})();

export const workspaceRequiresSignIn =
  process.env.NEXT_PUBLIC_DEMO_MODE !== "true" &&
  Boolean(process.env.NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY);
