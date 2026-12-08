import React, { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import "./style.css";

type Obj = Record<string, any>;

const stages = [
  ["Analyse requirements", "analyse-requirements", "analysis"],
  ["Historical bug analysis", "analyse-bug-patterns", "bug_analysis"],
  ["Risk analysis", "analyse-risks", "risks"],
  ["Deep test case generation", "generate-testcases", "cases"],
  ["Remove duplicates", "remove-duplicates", ""],
  ["Initial coverage", "check-coverage", "coverage"],
  ["Initial quality evaluation", "evaluate-testcases", "evaluation"],
  ["Identify missing scenarios", "identify-missing", "missing"],
  ["Improve test cases", "improve-testcases", "improved"],
  ["Final duplicate removal", "remove-duplicates", ""],
  ["Final coverage", "check-coverage", "coverage"],
  ["Final quality evaluation", "evaluate-testcases", "evaluation"],
];

const reports = [
  ["Final test cases", "download", "cases"],
  ["QA evaluation report", "report", "evaluation"],
  ["Coverage report", "coverage-report", "coverage"],
];

async function api(path: string, options?: RequestInit) {
  const r = await fetch("/api/" + path, options);
  const data = await r.json();
  if (!r.ok)
    throw Error(
      `${r.status}: ${
        typeof data.detail === "string"
          ? data.detail
          : JSON.stringify(data.detail ?? data)
      }`,
    );
  return data;
}

function App() {
  const [id, setId] = useState(localStorage.getItem("qa-id") || "");
  const [draft, setDraft] = useState(id);
  const [projects, setProjects] = useState<Obj[]>([]);
  const [p, setP] = useState<Obj | null>(null);
  const [health, setHealth] = useState<Obj | null>(null);
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");
  const [response, setResponse] = useState<Obj | null>(null);
  const [mode, setMode] = useState("individual");
  const [page, setPage] = useState("Workflow");
  const [dark, setDark] = useState(
    localStorage.getItem("qa-theme") === "dark",
  );
  const [query, setQuery] = useState("");
  const [module, setModule] = useState("All");
  const [done, setDone] = useState<string[]>([]);

  async function refresh(pid = id) {
    setProjects(await api("studio/projects"));
    if (pid) {
      const data = await api(
        "studio/projects/" + encodeURIComponent(pid),
      );
      setP(data);
    } else setP(null);
  }

  useEffect(() => {
    api("health")
      .then(setHealth)
      .catch((e) => setError(e.message));
    refresh().catch((e) => setError(e.message));
  }, []);

  useEffect(() => {
    if (!busy || !id) return;
    const t = setInterval(
      () =>
        api("studio/projects/" + encodeURIComponent(id))
          .then(setP)
          .catch(() => {}),
      2500,
    );
    return () => clearInterval(t);
  }, [busy, id]);

  useEffect(() => {
    document.documentElement.classList.toggle("dark", dark);
    localStorage.setItem("qa-theme", dark ? "dark" : "light");
  }, [dark]);

  async function task(label: string, fn: () => Promise<void>) {
    if (busy) return;
    setBusy(label);
    setError("");
    setResponse(null);
    try {
      await fn();
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
      try {
        await refresh();
      } catch {}
    } finally {
      setBusy("");
    }
  }

  async function select(pid: string) {
    await refresh(pid);
    setId(pid);
    setDraft(pid);
    localStorage.setItem("qa-id", pid);
    setDone([]);
  }

  function upload(file: File | undefined, path: string) {
    if (!file) return;
    void task("Uploading " + file.name, async () => {
      if (file.size > 5 * 1024 * 1024)
        throw Error("Maximum upload size is 5 MB.");
      const f = new FormData();
      f.append("file", file);
      if (path !== "upload") f.append("project_id", id);
      const data = await api(path, { method: "POST", body: f });
      setResponse(data);
      if (path === "upload") await select(data.project_id);
      else {
        setDone([]);
        await refresh();
      }
    });
  }

  function run(endpoint: string, label: string, index?: number) {
    void task(label, async () => {
      const data = await api(endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ project_id: id }),
      });
      setResponse(data);
      await refresh();
      if (data.status === "incomplete")
        throw Error(
          `Stopped at ${data.failed_stage}: ${JSON.stringify(data.error, null, 2)}. Resolve the error and resume using the same project ID.`,
        );
      if (index !== undefined)
        setDone((old) => [...old, String(index)]);
    });
  }

  const cases: Obj[] = p?.cases ?? [];
  const modules = Array.from(
    new Set(cases.map((c) => String(c.module ?? "Unspecified"))),
  );
  const visible = cases.filter(
    (c) =>
      (module === "All" || c.module === module) &&
      JSON.stringify(c).toLowerCase().includes(query.toLowerCase()),
  );
  const score = p?.evaluation?.overall_score;
  const s = p?.stages ?? {};
  const stageCount = Object.values(s).filter(Boolean).length;
  const ready = !!p && !busy;

  return (
    <div className="shell">
      <aside>
        <div className="brand">
          <span className="mark">Q</span>
          <div>
            QualiForge AI
            <small>AI Quality Platform</small>
          </div>
        </div>
        <div className="navlabel">WORKSPACE</div>
        {["Dashboard", "Projects", "Workflow", "Test cases", "Reports"].map(
          (n) => (
            <button
              key={n}
              className={"nav " + (page === n ? "active" : "")}
              onClick={() => setPage(n)}
            >
              {n}
            </button>
          ),
        )}
        <div className="bottom">
          <span className={"dot " + (health ? "online" : "")} />
          {health ? `Backend ${health.version}` : "Backend unavailable"}
          <button className="secondary" onClick={() => setDark(!dark)}>
            {dark ? "Light mode" : "Dark mode"}
          </button>
          <a
            href="http://127.0.0.1:8000/docs"
            target="_blank"
            rel="noreferrer"
          >
            Swagger API ↗
          </a>
        </div>
      </aside>
      <main>
        <header>
          <div>
            <div className="eyebrow">/ QUALITY ENGINEERING</div>
            <h1>{page}</h1>
            <p>Design, review and improve test coverage with AI assistance.</p>
          </div>
          <button
            className="secondary"
            disabled={!!busy}
            onClick={() => void task("Refreshing", () => refresh())}
          >
            Refresh data
          </button>
        </header>
        {error && (
          <div role="alert" className="error">
            {error}
          </div>
        )}
        {busy && (
          <div role="status" className="notice">
            <span className="spinner" /> {busy} — request in progress. Do not
            start another request.
          </div>
        )}

        <div className="metrics">
          {[
            ["Test cases", cases.length],
            [
              "Quality score",
              score == null ? "Not assessed" : String(score) + " / 100",
            ],
            ["Test objectives", p?.requirements?.length ?? 0],
            ["Reported gaps", p?.gaps?.length ?? 0],
          ].map(([k, v]) => (
            <div className="panel metric" key={k}>
              <small>{k}</small>
              <strong>{v}</strong>
            </div>
          ))}
        </div>
        {(page === "Projects" || page === "Workflow") && (
          <section className="panel">
            <h2>Project input</h2>
            <p>Upload a new document or resume a saved Swagger project.</p>
            <div className="inputs">
              <label>
                Primary document
                <input
                  disabled={!!busy}
                  type="file"
                  accept=".xlsx,.csv,.pdf,.docx,.txt"
                  onChange={(e) => {
                    upload(e.target.files?.[0], "upload");
                    e.target.value = "";
                  }}
                />
              </label>
              <label>
                Saved project
                <select
                  disabled={!!busy}
                  value={projects.some((x) => x.id === id) ? id : ""}
                  onChange={(e) =>
                    void task("Loading project", () => select(e.target.value))
                  }
                >
                  <option value="">Select project</option>
                  {projects.map((x) => (
                    <option key={x.id} value={x.id}>
                      {x.filename} · {x.id.slice(0, 8)}
                    </option>
                  ))}
                </select>
              </label>
            </div>
            <div className="inline">
              <input
                aria-label="Existing project ID"
                placeholder="Paste existing project ID"
                value={draft}
                disabled={!!busy}
                onChange={(e) => setDraft(e.target.value)}
              />
              <button
                disabled={!draft.trim() || !!busy}
                onClick={() =>
                  void task("Loading project", () => select(draft.trim()))
                }
              >
                Resume project
              </button>
            </div>
            {p && (
              <p className="mono">
                {p.filename} · {id}
              </p>
            )}
            <div className="inputs">
              <label>
                Additional requirements (optional)
                <input
                  disabled={!ready}
                  type="file"
                  accept=".xlsx,.csv,.pdf,.docx,.txt"
                  onChange={(e) => {
                    upload(e.target.files?.[0], "upload-requirements");
                    e.target.value = "";
                  }}
                />
              </label>
              <label>
                Historical bugs (optional)
                <input
                  disabled={!ready}
                  type="file"
                  accept=".xlsx,.csv,.pdf,.docx,.txt"
                  onChange={(e) => {
                    upload(e.target.files?.[0], "upload-bugs");
                    e.target.value = "";
                  }}
                />
              </label>
            </div>
            <small>
              Attaching new input invalidates previous analysis. Use approved
              non-sensitive data only.
            </small>
          </section>
        )}
        {page === "Workflow" && (
          <section className="panel">
            <div className="sectionhead">
              <div>
                <h2>Processing workflow</h2>
                <p>Saved checkpoints are refreshed while processing.</p>
              </div>
              <div className="tabs">
                {["individual", "automatic"].map((m) => (
                  <button
                    key={m}
                    className={mode === m ? "selected" : "secondary"}
                    disabled={!!busy}
                    onClick={() => setMode(m)}
                  >
                    {m}
                  </button>
                ))}
              </div>
            </div>
            {mode === "automatic" ? (
              <div className="auto">
                <h2>Complete AI workflow</h2>
                <p>
                  {stageCount} saved checkpoint fields available. This is not a
                  percentage or a live batch count.
                </p>
                <button
                  disabled={!ready}
                  onClick={() =>
                    run("generate-complete", "Automatic workflow")
                  }
                >
                  Generate complete / Resume
                </button>
                <div className="checkpoint">
                  {Object.entries(s).map(([k, v]) => (
                    <span key={k}>
                      {v ? "✓" : "○"} {k.replaceAll("_", " ")}
                    </span>
                  ))}
                </div>
              </div>
            ) : (
              <div>
                {stages.map(([label, endpoint, key], i) => (
                  <div className="stage" key={i}>
                    <span className="number">
                      {String(i + 1).padStart(2, "0")}
                    </span>
                    <div>
                      <b>{label}</b>
                      <small>POST /{endpoint}</small>
                    </div>
                    <span className="state">
                      {done.includes(String(i))
                        ? "Ran this session"
                        : key && s[key]
                          ? "Saved output"
                          : "Not verified"}
                    </span>
                    <button
                      className="secondary"
                      disabled={!ready}
                      onClick={() => run(endpoint, label, i)}
                    >
                      Run
                    </button>
                  </div>
                ))}
              </div>
            )}
            <small>
              Run individual stages in order; skip historical bug analysis when
              no bugs are supplied. Saved coverage/evaluation may be initial or
              final; check improvement status. Running earlier stages can
              invalidate later results.
            </small>
          </section>
        )}
        {page === "Dashboard" && (
          <section className="panel">
            <h2>Test cases by module</h2>
            {!cases.length ? (
              <p>No saved cases. Select a project in Projects.</p>
            ) : (
              modules.map((m) => {
                const n = cases.filter((c) => c.module === m).length;
                return (
                  <div key={m} className="barrow">
                    <div>
                      {m}
                      <span>{n}</span>
                    </div>
                    <div className="track">
                      <div
                        style={{ width: `${(n / cases.length) * 100}%` }}
                      />
                    </div>
                  </div>
                );
              })
            )}
            <h2 className="mt-6">Quality criteria</h2>
            {Object.entries(p?.evaluation?.scores ?? {}).map(([k, v]) => (
              <div className="stage" key={k}>
                <span>{k}</span>
                <b>{v == null ? "Not assessed" : String(v)}</b>
              </div>
            ))}
            <p>
              AI design scores are estimates, not execution pass rates.
            </p>
          </section>
        )}
        {page === "Test cases" && (
          <section className="panel">
            <h2>Test case explorer</h2>
            <div className="inline">
              <input
                placeholder="Search test cases"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
              />
              <select
                value={module}
                onChange={(e) => setModule(e.target.value)}
              >
                <option>All</option>
                {modules.map((m) => (
                  <option key={m}>{m}</option>
                ))}
              </select>
            </div>
            <p>{visible.length} matching cases</p>
            <div className="tablewrap">
              <table>
                <thead>
                  <tr>
                    {["ID", "Module", "Scenario", "Priority", "Expected result"].map(
                      (h) => (
                        <th key={h}>{h}</th>
                      ),
                    )}
                  </tr>
                </thead>
                <tbody>
                  {visible.map((c, i) => (
                    <tr key={i}>
                      <td>{c.test_case_id}</td>
                      <td>{c.module}</td>
                      <td>
                        <details>
                          <summary>{c.test_scenario}</summary>
                          <pre>{JSON.stringify(c, null, 2)}</pre>
                        </details>
                      </td>
                      <td>{c.priority}</td>
                      <td>{c.expected_result}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        )}
        {(page === "Reports" || page === "Workflow") && (
          <section className="panel">
            <h2>Excel reports</h2>
            <p>
              {s.complete
                ? "Automatic workflow marked complete."
                : s.improved && s.coverage && s.evaluation
                  ? "Improved suite has saved coverage and evaluation."
                  : "Available downloads may be intermediate."}{" "}
              Actual test execution and QA approval are still required.
            </p>
            {reports.map(([label, path, key]) => (
              <div className="stage" key={path}>
                <div>
                  <b>{label}</b>
                  <small>Excel workbook</small>
                </div>
                <button
                  disabled={!ready || !s[key]}
                  className="secondary"
                  onClick={() =>
                    void task("Downloading " + label, async () => {
                      const r = await fetch(
                        `/api/${path}/${encodeURIComponent(id)}`,
                      );
                      if (!r.ok)
                        throw Error(`${r.status}: ${await r.text()}`);
                      const url = URL.createObjectURL(await r.blob());
                      const a = document.createElement("a");
                      a.href = url;
                      a.download = path + ".xlsx";
                      a.click();
                      setTimeout(() => URL.revokeObjectURL(url), 1000);
                    })
                  }
                >
                  Download
                </button>
              </div>
            ))}
          </section>
        )}
        {response && (
          <section className="panel">
            <details>
              <summary>Latest API response</summary>
              <pre>{JSON.stringify(response, null, 2)}</pre>
            </details>
          </section>
        )}
        <footer>
          Local workspace · No paid subscription required · Provider quotas apply
        </footer>
      </main>
    </div>
  );
}

createRoot(document.getElementById("root")!).render(<App />);
