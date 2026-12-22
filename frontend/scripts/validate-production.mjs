const requireHttps = (name) => {
  let url;
  try { url = new URL(process.env[name] ?? ""); } catch { /* reported below */ }
  if (
    !url ||
    url.protocol !== "https:" ||
    url.username ||
    url.password ||
    url.hostname.endsWith(".localhost") ||
    url.hostname === "localhost" ||
    url.hostname === "127.0.0.1"
  ) {
    throw new Error(`${name} must be a public HTTPS URL.`);
  }
};

requireHttps("SITE_URL");
requireHttps("NEXT_PUBLIC_API_URL");
if (!process.env.NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY?.startsWith("pk_live_")) {
  throw new Error("A live Clerk publishable key is required for this production image.");
}
