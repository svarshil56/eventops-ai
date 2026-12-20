/**
 * Lightweight client-side auth header bridge.
 * ClerkAuthBridge registers Clerk's `getToken` callback when Clerk is active.
 * In Demo Mode (or when Clerk is unconfigured), no Authorization header is sent.
 */

type TokenGetter = () => Promise<string | null>;

let tokenGetter: TokenGetter | null = null;

export function registerAuthTokenGetter(getter: TokenGetter | null): void {
  tokenGetter = getter;
}

export async function getAuthToken(): Promise<string | null> {
  if (!tokenGetter) {
    return null;
  }
  try {
    return await tokenGetter();
  } catch {
    return null;
  }
}

export async function getAuthHeaders(
  extra: Record<string, string> = {},
): Promise<Record<string, string>> {
  const token = await getAuthToken();
  if (!token) {
    return { ...extra };
  }
  return {
    ...extra,
    Authorization: `Bearer ${token}`,
  };
}
