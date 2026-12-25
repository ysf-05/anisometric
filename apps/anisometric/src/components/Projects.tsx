import "./instruments.css";
import { useEffect, useRef, useState } from "react";
import { Button, Formula } from "./ui";
import { ApiError, failureText, RequestGate } from "../data/live";
import { downloadFile, pack, projectCall, unpack } from "../data/projects";
import type { Project, ResearchState } from "../data/projects";
import "./guidance.css";
export default function Projects({
  state,
  active,
  dirty,
  onActive,
  onOpen,
  onReset,
  onNotes,
  client = projectCall,
}: {
  client?: typeof projectCall;
  state: ResearchState;
  active: Project | null;
  dirty: boolean;
  onActive: (p: Project) => void;
  onOpen: (p: Project, s: ResearchState) => void;
  onReset: () => void;
  onNotes: (s: string) => void;
}) {
  const [query, setQuery] = useState("");
  const [list, setList] = useState<Project[] | null>(null),
    [listLoading, setListLoading] = useState(true),
    [listError, setListError] = useState(""),
    [title, setTitle] = useState(active?.name ?? "My materials investigation"),
    [error, setError] = useState(""),
    [message, setMessage] = useState(""),
    [busy, setBusy] = useState(false);
  const listGate = useRef(new RequestGate());
  const refresh = async () => {
    setListLoading(true);
    setListError("");
    await listGate.current.run(
      () => client<{ projects: Project[] }>("list", {}),
      (r) => {
        setList(r.projects);
        setListLoading(false);
      },
      (e) => {
        setListError(failureText(e));
        setListLoading(false);
      },
    );
  };
  useEffect(() => {
    void refresh();
    return () => listGate.current.invalidate();
  }, []);
  useEffect(() => {
    if (active) setTitle(active.name);
  }, [active?.id]);
  async function action(task: () => Promise<void>) {
    setError("");
    setMessage("");
    setBusy(true);
    try {
      await task();
      await refresh();
    } catch (e) {
      setError(
        e instanceof ApiError
          ? failureText(e)
          : e instanceof Error
            ? "project_import: " + e.message
            : "Project operation failed; draft retained.",
      );
    } finally {
      setBusy(false);
    }
  }
  const projects = list ?? [];
  const matches =
    projects.length > 3
      ? projects.filter((p) =>
          p.name.toLowerCase().includes(query.trim().toLowerCase()),
        )
      : projects;
  return (
    <div className="research-projects page-enter">
      <div className="workspace-intro">
        <div>
          <p className="eyebrow">PROJECTS</p>
          <h1>Save and reopen your work.</h1>
          <p>
            {import.meta.env.VITE_HOSTED
              ? "Projects stay in this browser. Export a backup before clearing site data or switching devices."
              : "Save investigations, structures, shortlists and notes on this computer."}
          </p>
        </div>
      </div>
      {error && <p role="alert">{error}</p>}
      {message && <p role="status">{message}</p>}
      <dl className="session-ledger">
        {Object.entries({
          Investigations: state.investigations.length,
          Screenings: state.screenings?.length ?? 0,
          Structures: Object.keys(state.structures).length,
          Shortlisted: Object.keys(state.shortlist).length,
        }).map(([label, n]) => (
          <div key={label}>
            <dt>{label}</dt>
            <dd>{n.toString().padStart(2, "0")}</dd>
          </div>
        ))}
      </dl>
      {Object.keys(state.shortlist).length > 0 && (
        <div className="session-preview">
          <span>Shortlist</span>
          {Object.entries(state.shortlist)
            .slice(0, 5)
            .map(([key, material]) => (
              <span key={key}>
                <Formula value={material.row.original_formula!} /> ·{" "}
                {material.response.units}
              </span>
            ))}
          {Object.keys(state.shortlist).length > 5 && (
            <span>+{Object.keys(state.shortlist).length - 5} more</span>
          )}
        </div>
      )}
      <section className="project-session">
        <p className="project-session-status">
          <b>{active?.name ?? "Unsaved session"}</b> ·{" "}
          {dirty ? "Unsaved changes" : "Saved snapshot unchanged"}
          {active
            ? ` · revision ${active.revision} · ${active.origin === "local_saved" ? "Saved locally" : "Imported snapshot"}`
            : ""}
        </p>
        <label>
          Project name
          <input
            aria-label="Project name"
            maxLength={120}
            value={title}
            onChange={(e) => setTitle(e.target.value)}
          />
        </label>
        <div className="inline-actions">
          <Button
            kind={active ? "secondary" : "primary"}
            disabled={busy || !title.trim()}
            onClick={() =>
              void action(async () => {
                const p = await client<Project>("create", {
                  name: title,
                  source_project_id: active?.id ?? null,
                  document: pack(state),
                });
                onActive(p);
                setMessage(
                  "Project created with the current research snapshot.",
                );
              })
            }
          >
            Create project from session
          </Button>
          <Button
            kind={active ? "primary" : "secondary"}
            disabled={busy || !active}
            onClick={() =>
              void action(async () => {
                const p = await client<Project>("save", {
                  id: active!.id,
                  revision: active!.revision,
                  document: pack(state),
                });
                onActive(p);
                setMessage(
                  "Research snapshot saved. No predictions recalculated.",
                );
              })
            }
          >
            Save project
          </Button>
          <Button
            disabled={busy || !active || !title.trim()}
            onClick={() =>
              void action(async () => {
                const p = await client<Project>("rename", {
                  id: active!.id,
                  revision: active!.revision,
                  name: title,
                });
                onActive(p);
                setMessage(
                  "Project renamed; research draft remains unchanged.",
                );
              })
            }
          >
            Rename project
          </Button>
          <Button
            onClick={() => {
              if (
                !dirty ||
                window.confirm(
                  "Start an empty session? Unsaved changes will be discarded. Saved projects remain available.",
                )
              )
                onReset();
            }}
          >
            New empty session
          </Button>
        </div>
        <label>
          Research notes
          <textarea
            aria-label="Research notes"
            rows={5}
            maxLength={100000}
            value={state.notes}
            onChange={(e) => onNotes(e.target.value)}
          />
        </label>
      </section>
      <section className="project-backups">
        <h2>Backups and import</h2>
        <div className="inline-actions">
          <Button
            disabled={busy || !active}
            onClick={() =>
              void action(async () => {
                downloadFile(
                  await client("export", { id: active!.id }),
                  "anisometric-project.json",
                );
                setMessage(
                  "Exported the last saved project. Save first to include current unsaved changes.",
                );
              })
            }
          >
            Export saved project JSON
          </Button>
          <Button
            onClick={() =>
              downloadFile(
                {
                  contract: "anisometric-recovery-draft-v1",
                  document: pack(state),
                  qualification:
                    "Unverified unsaved draft. Import through the recovery option; never scientific verification.",
                },
                "anisometric-recovery-draft.json",
              )
            }
          >
            Export current recovery draft
          </Button>
          <Button
            disabled={busy || !active}
            onClick={() =>
              void action(async () => {
                downloadFile(
                  await client<string>("summary", { id: active!.id }, true),
                  "anisometric-research-summary.md",
                  "text/markdown",
                );
              })
            }
          >
            Export saved research summary
          </Button>
        </div>
        <label className="project-import">
          <span>Import a project or recovery file (JSON, up to 16 MB)</span>
          <input
            aria-label="Import research project"
            type="file"
            accept=".json,application/json"
            disabled={busy}
            onChange={(e) => {
              const file = e.target.files?.[0];
              e.target.value = "";
              if (!file) return;
              void action(async () => {
                if (file.size > 16000000)
                  throw new Error("Project exceeds the 16 MB bound.");
                let value = JSON.parse(await file.text());
                if (value.contract === "anisometric-recovery-draft-v1") {
                  // Recovery drafts lack a trusted hash: the server assigns imported/unverified status.
                  value = await client("recovery", {
                    document: value.document,
                    name: "Recovered research draft",
                  });
                  const p = value as Project;
                  onOpen(p, unpack(p.document));
                  return;
                }
                const p = await client<Project>("import", { package: value });
                onOpen(p, unpack(p.document));
                setMessage(
                  "Imported as a separate unverified historical project; no existing project replaced.",
                );
              });
            }}
          />
        </label>
      </section>
      <h2>Saved projects</h2>
      {projects.length > 3 && (
        <label className="project-filter">
          Find a project{" "}
          <input
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search by name…"
          />
        </label>
      )}
      {projects.length > 3 && !matches.length && (
        <p role="status">No project names match this search.</p>
      )}
      <Button disabled={busy || listLoading} onClick={() => void refresh()}>
        Refresh project list
      </Button>
      {listLoading ? (
        <p className="stage-empty" role="status">
          Loading saved projects…
        </p>
      ) : listError ? (
        <p className="stage-empty form-error" role="alert">
          Could not load saved projects. {listError}
        </p>
      ) : list?.length === 0 ? (
        <p className="stage-empty">No saved projects yet.</p>
      ) : null}
      <div className="project-list">
        {matches.map((p) => (
          <article key={p.id}>
            <h3>{p.name}</h3>
            <p>
              Revision {p.revision} ·{" "}
              {new Date(p.updated * 1000).toLocaleString()} ·{" "}
              {p.origin === "local_saved"
                ? "Saved locally"
                : "Imported snapshot"}
              {p.archived ? " · in local trash" : ""}
            </p>
            <div className="inline-actions">
              <Button
                disabled={busy || !!p.archived}
                onClick={() => {
                  if (
                    dirty &&
                    !window.confirm(
                      "Open this saved project and discard unsaved changes? Export a recovery draft first if needed.",
                    )
                  )
                    return;
                  void action(async () => {
                    const v = await client<Project>("get", { id: p.id });
                    onOpen(v, unpack(v.document));
                    setTitle(v.name);
                    setMessage(
                      "Opened. Results are shown exactly as saved; nothing was recalculated.",
                    );
                  });
                }}
              >
                Open<span className="sr-only"> {p.name}</span>
              </Button>
              <Button
                kind="ghost"
                disabled={busy}
                onClick={() =>
                  void action(async () => {
                    await client(p.archived ? "restore" : "archive", {
                      id: p.id,
                      revision: p.revision,
                    });
                    if (!p.archived && active?.id === p.id) onReset();
                    setMessage(
                      p.archived
                        ? "Project restored."
                        : "Project moved to local trash; restore remains available.",
                    );
                  })
                }
              >
                {p.archived
                  ? "Restore project"
                  : "Delete project (recoverable)"}
              </Button>
            </div>
          </article>
        ))}
      </div>
    </div>
  );
}
