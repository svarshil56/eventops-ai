import { SignIn } from "@clerk/nextjs";

export default function SignInPage() {
  const clerkReady =
    process.env.NEXT_PUBLIC_DEMO_MODE !== "true" &&
    Boolean(process.env.NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY);

  return (
    <main className="flex min-h-screen flex-col items-center justify-center px-4 py-12 text-[var(--text-primary)]">
      <div className="mb-8 max-w-2xl text-center">
        <p className="text-xs font-medium uppercase tracking-[0.22em] text-[#FB3640]">
          SAARTHI
        </p>
        <h1 className="font-display mt-2 text-4xl font-normal tracking-tight text-[#E3DAC9] sm:text-5xl">
          Sign in to SAARTHI
        </h1>
        <p className="mt-2 text-sm text-[#D2D2D2]">
          Continue to your i.FEST companion.
        </p>
      </div>
      {clerkReady ? (
        <SignIn forceRedirectUrl="/chat" />
      ) : (
        <div className="max-w-md rounded-xl border border-[var(--border-subtle)] bg-[#1B1B1B] p-6 text-center text-sm text-[#D2D2D2] shadow-[var(--shadow-soft)]">
          Sign-in is currently unavailable. Please try again later.
        </div>
      )}
    </main>
  );
}
