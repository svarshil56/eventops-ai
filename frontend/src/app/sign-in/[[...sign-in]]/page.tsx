import { SignIn } from "@clerk/nextjs";

export default function SignInPage() {
  const clerkReady =
    process.env.NEXT_PUBLIC_DEMO_MODE !== "true" &&
    Boolean(process.env.NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY);

  return (
    <main className="flex min-h-screen flex-col items-center justify-center px-4 py-12 text-[var(--text-primary)]">
      <div className="mb-8 text-center">
        <p className="text-xs font-medium uppercase tracking-[0.22em] text-[#d48374]">
          EventOps AI
        </p>
        <h1 className="font-display mt-2 text-5xl font-normal tracking-tight text-[#f4eff8]">
          Sign in to Operations Studio
        </h1>
        <p className="mt-2 text-sm text-[#b8adc5]">
          Protected organiser workspace for RAG, live SQL intelligence, and capacity alerts.
        </p>
      </div>
      {clerkReady ? (
        <SignIn />
      ) : (
        <div className="max-w-md rounded-xl border border-[var(--border-subtle)] bg-[#1a1423] p-6 text-center text-sm text-[#b8adc5] shadow-[var(--shadow-soft)]">
          Clerk authentication is not active in this environment. Set{" "}
          <code className="rounded bg-[#281f35] px-1.5 py-0.5 text-xs text-[#f4eff8]">
            NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY
          </code>{" "}
          and disable demo mode to enable sign-in.
        </div>
      )}
    </main>
  );
}
