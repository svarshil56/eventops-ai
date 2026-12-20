"use client";

import { useAuth } from "@clerk/nextjs";
import { useEffect } from "react";
import { registerAuthTokenGetter } from "@/lib/auth";

/**
 * Syncs Clerk's session token getter into the shared API client helper
 * so all service calls automatically attach `Authorization: Bearer <jwt>`.
 */
export function ClerkAuthBridge() {
  const { getToken, isSignedIn } = useAuth();

  useEffect(() => {
    if (!isSignedIn) {
      registerAuthTokenGetter(null);
      return;
    }
    registerAuthTokenGetter(() => getToken());
    return () => registerAuthTokenGetter(null);
  }, [getToken, isSignedIn]);

  return null;
}
