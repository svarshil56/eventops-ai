"use client";

import { UserButton } from "@clerk/nextjs";

const CLERK_ACTIVE =
  process.env.NEXT_PUBLIC_DEMO_MODE !== "true" &&
  Boolean(process.env.NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY);

/**
 * Renders Clerk's UserButton in the top header when Clerk authentication is active.
 * Renders nothing in Demo Mode or when publishable key is unset.
 */
export function ClerkUserControl() {
  if (!CLERK_ACTIVE) {
    return null;
  }
  return <UserButton />;
}
