import { useEffect, useState } from "react";
import { FileText, Moon, ShieldCheck, Sparkles, Sun, Activity } from "lucide-react";

interface HealthPayload {
  status: string;
  service: string;
  version: string;
  environment: string;
  python_version: string;
}

export function App() {
  const [darkMode, setDarkMode] = useState(false);
  const [health, setHealth] = useState<HealthPayload | null>(null);
  const [healthError, setHealthError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    document.documentElement.classList.toggle("dark", darkMode);
  }, [darkMode]);

  useEffect(() => {
    const controller = new AbortController();

    async function checkBackend() {
      try {
        setLoading(true);
        setHealthError(null);
        const res = await fetch("/api/v1/health", { signal: controller.signal });
        if (!res.ok) {
          throw new Error(`HTTP ${res.status}`);
        }
        const data: HealthPayload = await res.json();
        setHealth(data);
      } catch (err) {
        if ((err as Error).name !== "AbortError") {
          setHealth(null);
          setHealthError("Backend health endpoint unreachable");
        }
      } finally {
        setLoading(false);
      }
    }

    void checkBackend();
    return () => controller.abort();
  }, []);

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 transition-colors dark:bg-slate-950 dark:text-slate-100">
      <header className="border-b border-slate-200 bg-white/80 backdrop-blur dark:border-slate-800 dark:bg-slate-900/80">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-indigo-600 text-white shadow-sm">
              <Sparkles className="h-5 w-5" />
            </div>
            <div>
              <h1 className="text-lg font-semibold tracking-tight">DocuMind AI</h1>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Enterprise Document Intelligence &amp; RAG Platform
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={() => setDarkMode((prev) => !prev)}
            aria-label={darkMode ? "Switch to light mode" : "Switch to dark mode"}
            className="inline-flex items-center gap-2 rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200 dark:hover:bg-slate-700"
          >
            {darkMode ? <Sun className="h-4 w-4 text-cyan-400" /> : <Moon className="h-4 w-4 text-indigo-600" />}
            <span>{darkMode ? "Light" : "Dark"}</span>
          </button>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-6 py-12">
        <section className="rounded-2xl border border-slate-200 bg-white p-8 shadow-sm dark:border-slate-800 dark:bg-slate-900">
          <div className="inline-flex items-center gap-2 rounded-full bg-indigo-50 px-3 py-1 text-xs font-medium text-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-300">
            <span>Phase 1 Foundation</span>
          </div>

          <h2 className="mt-4 text-3xl font-bold tracking-tight">
            Workspace &amp; Environment Ready
          </h2>
          <p className="mt-3 max-w-2xl text-slate-600 dark:text-slate-300">
            DocuMind AI is initialized as a modular monolith with FastAPI, Python 3.13, React,
            TypeScript, and Tailwind CSS. Authentication, PostgreSQL + pgvector, document
            ingestion, and RAG pipelines will be layered incrementally across upcoming phases.
          </p>

          <div className="mt-8 grid gap-4 sm:grid-cols-3">
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 dark:border-slate-800 dark:bg-slate-950">
              <div className="flex items-center gap-2 text-sm font-medium text-slate-700 dark:text-slate-200">
                <Activity className="h-4 w-4 text-cyan-600 dark:text-cyan-400" />
                <span>Backend API Status</span>
              </div>
              <div className="mt-2 text-sm">
                {loading && <span className="text-slate-500">Checking /api/v1/health...</span>}
                {!loading && health && (
                  <div className="space-y-1">
                    <span className="inline-flex items-center rounded-md bg-emerald-50 px-2 py-0.5 text-xs font-semibold text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300">
                      Connected ({health.status})
                    </span>
                    <p className="text-xs text-slate-500 dark:text-slate-400">
                      {health.service} v{health.version} · Python {health.python_version}
                    </p>
                  </div>
                )}
                {!loading && healthError && (
                  <span className="inline-flex items-center rounded-md bg-amber-50 px-2 py-0.5 text-xs font-medium text-amber-800 dark:bg-amber-950/60 dark:text-amber-300">
                    {healthError}
                  </span>
                )}
              </div>
            </div>

            <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 dark:border-slate-800 dark:bg-slate-950">
              <div className="flex items-center gap-2 text-sm font-medium text-slate-700 dark:text-slate-200">
                <ShieldCheck className="h-4 w-4 text-indigo-600 dark:text-indigo-400" />
                <span>Security Baseline</span>
              </div>
              <p className="mt-2 text-xs text-slate-500 dark:text-slate-400">
                Tenant-isolated schema design, untrusted-document prompt rules, and secret-safe env
                templates initialized.
              </p>
            </div>

            <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 dark:border-slate-800 dark:bg-slate-950">
              <div className="flex items-center gap-2 text-sm font-medium text-slate-700 dark:text-slate-200">
                <FileText className="h-4 w-4 text-cyan-600 dark:text-cyan-400" />
                <span>Next Milestone</span>
              </div>
              <p className="mt-2 text-xs text-slate-500 dark:text-slate-400">
                Phase 2: PostgreSQL + pgvector, SQLAlchemy 2.x, Alembic migrations, structured
                logging, and central error handling.
              </p>
            </div>
          </div>
        </section>
      </main>
    </div>
  );
}

export default App;
