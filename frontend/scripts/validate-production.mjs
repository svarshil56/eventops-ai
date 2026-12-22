const requireHttps = (name) => {
  let url;
  try { url = new URL(process.env[name] ?? ""); } catch { /* reported below */ }
  const hostedStaging = process.env.SAARTHI_BUILD_TIER === "hosted-staging";
  const permittedHost = hostedStaging ?
    url?.hostname.endsWith(".onrender.com") : url && !url.hostname.endsWith(".localhost") &&
      url.hostname !== "localhost" && url.hostname !== "127.0.0.1";
  if (!url || url.protocol !== "https:" || url.username || url.password || !permittedHost) {
    throw new Error(`${name} must be a public HTTPS URL.`);
  }
};

requireHttps("SITE_URL");
requireHttps("NEXT_PUBLIC_API_URL");
const prefix = process.env.SAARTHI_BUILD_TIER === "hosted-staging" ? "pk_test_" : "pk_live_";
if (!process.env.NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY?.startsWith(prefix)) {
  throw new Error(`A ${prefix} Clerk publishable key is required for this image.`);
}
