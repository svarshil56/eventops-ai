import Link from "next/link";
import { AppShell } from "@/components/layout/AppShell";

const aboutUrl = "https://www.ifest26.in/about";
const teaserUrl = "https://www.youtube.com/watch?v=RhhRM5DLep0";

const stats = [
  { label: "Festival theme", value: "Astral", detail: "Continuum" },
  { label: "Duration", value: "3 days", detail: "23–25 October 2026" },
  { label: "Edition", value: "2026", detail: "i.FEST" },
  { label: "Host", value: "DAU", detail: "Dhirubhai Ambani University" },
];

const about = [
  { title: "The festival", detail: "i.FEST brings technology and creativity together in a student-led techno-cultural celebration." },
  { title: "The vision", detail: "Astral Continuum draws on cosmic imagery to explore the possibilities of emerging technology." },
  { title: "The organisers", detail: "The IEEE Student Branch at Dhirubhai Ambani University, formerly DA-IICT, organises i.FEST." },
];

export function FestivalDashboard() {
  return (
    <AppShell
      title="Festival Dashboard"
      subtitle="i.FEST 2026 · Your festival companion"
      actions={
        <a href={aboutUrl} target="_blank" rel="noopener noreferrer" className="rounded-[var(--radius-control)] bg-[#FB3640] px-3.5 py-2 text-xs font-semibold text-[#0A0A0A] transition hover:bg-[#E52C36]">
          About i.FEST ↗
        </a>
      }
    >
      <div className="space-y-8">
        <section className="overflow-hidden rounded-[26px] border border-[#303030] bg-[#141414] px-6 py-8 text-[#E3DAC9] sm:px-9 sm:py-10">
          <div className="flex flex-col justify-between gap-8 lg:flex-row lg:items-end">
            <div className="max-w-2xl space-y-4">
              <div className="inline-flex items-center gap-2 rounded-full border border-white/15 bg-white/[0.07] px-3 py-1.5 text-[11px] font-medium tracking-wide text-white/90">
                <span className="h-2 w-2 rounded-full bg-[#FB3640]" />
                i.FEST 2026
              </div>
              <h2 className="font-display text-[2.8rem] leading-[0.98] tracking-tight text-[#E3DAC9] sm:text-6xl">
                Astral <span className="italic text-[#D2D2D2]">Continuum.</span>
              </h2>
              <p className="max-w-xl text-sm leading-relaxed text-[#D2D2D2]">
                A three-day celebration of technology and creativity at Dhirubhai Ambani University, where students explored ideas through workshops, keynotes and showcases.
              </p>
            </div>
            <div className="flex flex-wrap gap-2.5">
              <a href={aboutUrl} target="_blank" rel="noopener noreferrer" className="rounded-[var(--radius-control)] border border-[var(--border-strong)] bg-[#1B1B1B] px-4 py-2.5 text-xs font-medium text-[#D2D2D2] transition-colors hover:bg-[#252525] hover:text-[#E3DAC9]">
                Official About page ↗
              </a>
              <Link
                href="/chat"
                className="rounded-[var(--radius-control)] bg-[#FB3640] px-4 py-2.5 text-xs font-semibold text-[#0A0A0A] transition hover:bg-[#E52C36]"
              >
                Chat with SAARTHI →
              </Link>
            </div>
          </div>
        </section>

        <section aria-label="Festival at a glance" className="grid grid-cols-2 gap-3 lg:grid-cols-4">
          {stats.map((stat) => (
            <article key={stat.label} className="rounded-[var(--radius-card)] border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-4 sm:p-5">
              <h3 className="text-[10px] font-semibold uppercase tracking-[0.14em] text-[#969696]">{stat.label}</h3>
              <div className="font-display mt-3 text-3xl text-[#E3DAC9] sm:text-4xl">{stat.value}</div>
              <p className="mt-1.5 text-[11px] text-[#D2D2D2]">{stat.detail}</p>
            </article>
          ))}
        </section>

        <section className="grid gap-8 lg:grid-cols-[1.5fr_1fr]">
          <div className="space-y-3">
            <div className="flex items-center justify-between gap-3">
              <h3 className="text-sm font-medium text-[#E3DAC9]">About i.FEST</h3>
              <a href={aboutUrl} target="_blank" rel="noopener noreferrer" className="text-xs text-[#969696] hover:text-[#E3DAC9]">Official source ↗</a>
            </div>
            <div className="divide-y divide-[var(--border-subtle)] overflow-hidden rounded-[var(--radius-card)] border border-[var(--border-subtle)] bg-[#1B1B1B]">
              {about.map((item) => (
                <article key={item.title} className="flex gap-3 px-4 py-4">
                  <span aria-hidden="true" className="mt-1.5 h-2 w-2 shrink-0 rounded-full bg-[#FB3640]" />
                  <div>
                    <h4 className="text-sm font-medium text-[#E3DAC9]">{item.title}</h4>
                    <p className="mt-1 text-xs leading-relaxed text-[#D2D2D2]">{item.detail}</p>
                  </div>
                </article>
              ))}
            </div>
          </div>
          <div className="space-y-3">
            <h3 className="text-sm font-medium text-[#E3DAC9]">i.FEST official teaser</h3>
            <div className="overflow-hidden rounded-[var(--radius-card)] border border-[var(--border-subtle)] bg-[#1B1B1B]">
              <iframe
                className="aspect-video w-full"
                src="https://www.youtube-nocookie.com/embed/RhhRM5DLep0"
                title="i.FEST 2026 Official Teaser | Astral Continuum"
                loading="lazy"
                referrerPolicy="strict-origin-when-cross-origin"
                allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"
                allowFullScreen
              />
              <div className="flex items-center justify-between gap-3 px-4 py-3">
                <p className="text-xs text-[#D2D2D2]">Astral Continuum · 2026</p>
                <a href={teaserUrl} target="_blank" rel="noopener noreferrer" className="text-xs text-[#969696] hover:text-[#E3DAC9]">YouTube ↗</a>
              </div>
            </div>
          </div>
        </section>
      </div>
    </AppShell>
  );
}
