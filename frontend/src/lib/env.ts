/**
 * Public frontend environment configuration.
 * Never place secrets in NEXT_PUBLIC_* variables.
 */
export const env = {
  apiBaseUrl: process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000",
} as const;
