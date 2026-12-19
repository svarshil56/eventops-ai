import Link from "next/link";
import { fetchBackendHealth } from "@/services/health";

const MVP_PILLARS = [
  {
    title: "Document-Grounded RAG",
    phase: "Phases 2–4",
    description:
      "Incremental hybrid retrieval over event rulebooks, policies, and FAQs with Pinecone, BM25, RRF, cross-encoder reranking, and strict source citations.",
  },
  {
    title: "Live Database Intelligence",
    phase: "Phase 5",
    description:
      "Predefined, parameterized, read-only SQL tools over Neon PostgreSQL. Zero unrestricted LLM-generated SQL.",
  },
  {
    title: "Proactive Capacity Alerts",
    phase: "Phase 6",
    description:
      "Deterministic registration capacity threshold monitoring with duplicate prevention, alert history, and configurable thresholds.",
  },
] as const;

export default async function HomePage() {
  const health = await fetchBackendHealth();

  return (
    <main className="mx-auto flex min-h-screen max-w-5xl flex-col justify-between px-6 py-16">
      <div className="space-y-12">
        <header className="space-y-4">
          <div className="inline-flex items-center gap-2 rounded-full border border-slate-700 bg-slate-900/70 px-3 py-1 text-xs font-medium text-slate-300">
            <span
              className={`h-2 w-2 rounded-full ${health ? "bg-emerald-400" : "bg-amber-400"}`}
            />
            {health ? `Backend connected (${health.phase})` : "Phase 0 — Foundation Ready"}
          </div>
          <h1 className="text-4xl font-semibold tracking-tight text-white sm:text-5xl">
            EventOps AI
          </h1>
          <p className="max-w-2xl text-base leading-relaxed text-slate-300">
            An event intelligence layer sitting on top of your existing event-management platform.
            Built incrementally with verifiable retrieval, read-only SQL metrics, and deterministic
            operational alerts.
          </p>
          <div className="flex flex-wrap gap-3">
            <Link
              href="/chat"
              className="inline-flex items-center rounded-lg bg-sky-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-sky-500"
            >
              Open Retrieval & Chat →
            </Link>
            <Link
              href="/alerts"
              className="inline-flex items-center rounded-lg border border-slate-700 bg-slate-900 px-4 py-2 text-sm font-medium text-slate-200 transition hover:bg-slate-800"
            >
              View Alerts Dashboard
            </Link>
          </div>
        </header>

        <section className="grid gap-4 sm:grid-cols-3">
          {MVP_PILLARS.map((pillar) => (
            <article
              key={pillar.title}
              className="rounded-xl border border-slate-800 bg-slate-900/60 p-5"
            >
              <div className="mb-3 text-xs font-medium uppercase tracking-wider text-sky-400">
                {pillar.phase}
              </div>
              <h2 className="text-lg font-medium text-white">{pillar.title}</h2>
              <p className="mt-2 text-sm leading-relaxed text-slate-400">{pillar.description}</p>
            </article>
          ))}
        </section>

        <section className="rounded-xl border border-slate-800 bg-slate-900/40 p-5">
          <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-300">
            API Health Status
          </h2>
          {health ? (
            <dl className="mt-3 grid gap-3 text-sm sm:grid-cols-4">
              <div>
                <dt className="text-slate-500">Status</dt>
                <dd className="font-medium text-emerald-400">{health.status.toUpperCase()}</dd>
              </div>
              <div>
                <dt className="text-slate-500">Service</dt>
                <dd className="font-medium text-slate-200">{health.service}</dd>
              </div>
              <div>
                <dt className="text-slate-500">Version</dt>
                <dd className="font-medium text-slate-200">{health.version}</dd>
              </div>
              <div>
                <dt className="text-slate-500">Environment</dt>
                <dd className="font-medium text-slate-200">{health.environment}</dd>
              </div>
            </dl>
          ) : (
            <p className="mt-2 text-sm text-slate-400">
              Backend API is not currently reachable. Start FastAPI on port 8000 to verify live
              connectivity via <code className="text-slate-200">GET /health</code>.
            </p>
          )}
        </section>
      </div>

      <footer className="mt-12 border-t border-slate-800 pt-6 text-xs text-slate-500">
        EventOps AI · Phase 0 Repository Foundation · No live database or vector store connected yet.
      </footer>
    </main>
  );
}
