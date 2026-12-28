import { BookOpen, Globe, Layers } from "lucide-react";

const RESEARCH_MODES = [
  {
    title: "Web Research",
    description:
      "Plans subtopics, generates targeted queries, searches live web sources, verifies evidence support, and compiles a cited report.",
    icon: Globe,
  },
  {
    title: "Document Research",
    description:
      "Extracts text from PDF, DOCX, and TXT uploads, indexes chunks in pgvector, and retrieves relevant evidence with page references.",
    icon: BookOpen,
  },
  {
    title: "Combined Research",
    description:
      "Synthesizes uploaded documents and external web sources while keeping each evidence origin explicitly separated.",
    icon: Layers,
  },
];

export default function HomePage() {
  return (
    <div className="min-h-screen flex flex-col">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
          <div className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-indigo-600 text-sm font-semibold text-white">
              R
            </div>
            <span className="text-base font-semibold tracking-tight text-slate-900">
              ResearchPilot AI
            </span>
          </div>
          <span className="rounded-full border border-slate-200 bg-slate-50 px-3 py-1 text-xs font-medium text-slate-600">
            MVP Initialization
          </span>
        </div>
      </header>

      <main className="mx-auto flex w-full max-w-6xl flex-1 flex-col justify-center px-6 py-16">
        <div className="max-w-2xl">
          <p className="text-sm font-medium text-indigo-600">
            Intelligent Research. Reliable Evidence.
          </p>
          <h1 className="mt-3 text-4xl font-semibold tracking-tight text-slate-900 sm:text-5xl">
            Structured, citation-backed research powered by specialized agents.
          </h1>
          <p className="mt-5 text-base leading-relaxed text-slate-600">
            ResearchPilot AI combines a stateful LangGraph multi-agent workflow
            with hybrid Retrieval-Augmented Generation to plan queries, gather
            verifiable evidence, check citation support, and produce clear
            research reports.
          </p>
        </div>

        <section
          aria-label="Supported research modes"
          className="mt-14 grid gap-6 md:grid-cols-3"
        >
          {RESEARCH_MODES.map(({ title, description, icon: Icon }) => (
            <div
              key={title}
              className="rounded-xl border border-slate-200 bg-white p-6"
            >
              <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-indigo-50 text-indigo-600">
                <Icon className="h-5 w-5" aria-hidden="true" />
              </div>
              <h2 className="mt-4 text-base font-semibold text-slate-900">
                {title}
              </h2>
              <p className="mt-2 text-sm leading-relaxed text-slate-600">
                {description}
              </p>
            </div>
          ))}
        </section>
      </main>

      <footer className="border-t border-slate-200 bg-white">
        <div className="mx-auto max-w-6xl px-6 py-5 text-xs text-slate-500">
          ResearchPilot AI — Phase 1 foundation ready. Full research workspace,
          authentication, and document library connect in Phases 2–5.
        </div>
      </footer>
    </div>
  );
}
