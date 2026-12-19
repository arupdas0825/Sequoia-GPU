import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Download, Trash2 } from "lucide-react";
import { api, Action, bytes, preview } from "../services/api";
import { Workspace, Photo } from "../types";
import { Dialog } from "./Dialog";
import { PhotoCard } from "./PhotoCard";

const names = {
  exact: "Exact copies",
  near: "Near duplicates",
  visual: "Visually similar",
  burst: "Burst candidates",
};
const PAGE = 24;
export function Gallery({
  pid,
  mode,
}: {
  pid: number;
  mode: "dashboard" | "duplicates" | "review";
}) {
  const [data, set] = useState<Workspace>();
  const [error, fail] = useState("");
  const [busy, wait] = useState(false);
  const [selection, select] = useState<number[]>([]);
  const [inspect, view] = useState<Photo[]>([]);
  const [trash, confirm] = useState<Photo[]>([]);
  const [filter, change] = useState("All");
  const [page, go] = useState(0);
  const [search, query] = useState("");
  const [similarity, resultsFor] = useState<{
    source: string;
    engine: string;
    matches: { id: number; cosine: number }[];
  }>();
  async function review(task: () => Promise<unknown>) {
    if (busy) return;
    wait(true);
    fail("");
    try {
      await task();
      view([]);
      select([]);
      go(0);
      await reload();
    } catch (e) {
      view([]);
      fail((e as Error).message);
    } finally {
      wait(false);
    }
  }
  const reload = () =>
    api
      .workspace(pid)
      .then(set)
      .catch((e) => fail(e.message));
  useEffect(() => {
    reload();
  }, [pid]);
  async function action(kind: Action, ids: number[]) {
    if (busy) return;
    wait(true);
    fail("");
    try {
      await api.selection(pid, kind, ids);
      if (kind === "trash" || kind === "restore") {
        select([]);
        go(0);
      }
      confirm([]);
      view([]);
      await reload();
    } catch (e) {
      fail((e as Error).message);
      confirm([]);
      view([]);
    } finally {
      wait(false);
    }
  }
  const alert = error && (
    <div className="notice" role="alert">
      {error} <button onClick={() => location.reload()}>Refresh</button>
    </div>
  );
  if (!data) return <>{alert || "Loading photos…"}</>;
  const { project, photos, groups } = data;
  const dashboard = mode === "dashboard";
  const base = "/projects/" + pid;
  const all = photos.filter((p) => !p.trashed);
  const kept = all.filter((p) => p.kept);
  const deleted = photos.filter((p) => p.trashed);
  const analyzed = all.filter((p) => p.status === "analyzed");
  const byId = new Map(all.map((p) => [p.id, p]));
  const recommendations = new Set(groups.map((g) => g.recommended));
  const choices: Record<string, Photo[]> = {
    All: all,
    "Top rated": [...analyzed].sort((a, b) => b.quality! - a.quality!),
    "Review score": [...analyzed].sort(
      (a, b) => (b.ai?.score ?? b.quality!) - (a.ai?.score ?? a.quality!),
    ),
    ...(analyzed.some((p) => p.ai?.providers.face)
      ? { "Possible closed eyes": analyzed.filter((p) => p.ai?.closed) }
      : {}),
    ...(similarity
      ? {
          "Similar shots": similarity.matches.flatMap((m) => {
            const ph = byId.get(m.id);
            return ph && !ph.trashed ? [ph] : [];
          }),
        }
      : {}),
    Kept: kept,
    Faces: analyzed.filter((p) => (p.face_count ?? 0) > 0),
    "Possible blur": analyzed.filter((p) => p.blurry),
    Failed: all.filter((p) => p.status === "failed"),
    Trash: deleted,
  };
  const isTrash = filter === "Trash";
  const chosen = (isTrash ? deleted : all).filter((p) =>
    selection.includes(p.id),
  );
  const filterTo = (name: string) => {
    change(name);
    go(0);
    select([]);
    query("");
  };
  const toggle = (ids: number[]) =>
    select((prev) =>
      ids.every((id) => prev.includes(id))
        ? prev.filter((id) => !ids.includes(id))
        : Array.from(new Set([...prev, ...ids])),
    );
  const card = (p: Photo, pick: boolean) => (
    <PhotoCard
      key={p.id}
      photo={p}
      cosine={
        filter === "Similar shots"
          ? similarity?.matches.find((m) => m.id === p.id)?.cosine
          : undefined
      }
      pick={pick}
      busy={busy}
      selected={selection.includes(p.id)}
      toggle={() => toggle([p.id])}
      inspect={() => view([p])}
      keep={() =>
        action(p.trashed ? "restore" : p.kept ? "unkeep" : "keep", [p.id])
      }
    />
  );
  const categories = Object.keys(names).filter(
    (key) => mode === "review" || key === "exact" || key === "near",
  );
  const visible = groups.filter(
    (g) =>
      categories.includes(g.category) &&
      (filter === "All" || filter === g.category),
  );
  const group = visible[page];
  const members = group
    ? group.members.map((id) => byId.get(id)).filter((p): p is Photo => !!p)
    : [];
  const results = (choices[filter] || []).filter((p) =>
    p.relative_path.toLowerCase().includes(search.toLowerCase()),
  );
  const pages = dashboard ? Math.ceil(results.length / PAGE) : visible.length;
  const pager = pages > 1 && (
    <div className="actions">
      <button
        className="secondary"
        disabled={!page}
        onClick={() => go(page - 1)}
      >
        ← Previous
      </button>
      <span>
        {page + 1} / {pages}
      </span>
      <button
        className="secondary"
        disabled={page + 1 >= pages}
        onClick={() => go(page + 1)}
      >
        Next →
      </button>
    </div>
  );
  return (
    <>
      <div className="row">
        <div>
          <span className="eyebrow">
            {dashboard ? "Dashboard" : project.name}
          </span>
          <h1>
            {dashboard
              ? project.name
              : mode === "review"
                ? "Group Review"
                : "Duplicates"}
          </h1>
        </div>
        <div className="actions">
          {kept.length > 0 && (
            <a className="secondary" href={"/api" + base + "/export"} download>
              <Download size={16} />
              Export kept ({kept.length})
            </a>
          )}
          {dashboard && (
            <Link className="secondary" to={base + "/upload"}>
              Import photos
            </Link>
          )}
          <Link className="primary" to={base + "/processing"}>
            {project.status === "Processing" ? "View progress" : "Processing →"}
          </Link>
        </div>
      </div>
      {alert}
      {dashboard && (
        <details className="panel my-4">
          <summary className="cursor-pointer font-semibold">
            Review assistant ·{" "}
            {data.ai_models.length
              ? data.ai_models.join(" · ")
              : "Basic measurements"}{" "}
            · {data.votes} preferences
          </summary>
          <p className="small my-2">
            Select two analyzed photos and choose Compare. Use Prefer this frame
            to teach this project your taste. Review score sorts by the adjusted
            ranking. Keep and Trash stay independent.
          </p>
          <p className="small">
            For image search, enable EfficientNet, CLIP or DINOv2 and open an
            analyzed photo.{" "}
            <a
              className="underline"
              href="https://github.com/arupdas0825/Sequoia-GPU/blob/main/Docs/ai.md"
              target="_blank"
              rel="noreferrer"
            >
              Model setup guide ↗
            </a>
          </p>
          {!!data.votes && (
            <button
              className="secondary mt-3"
              disabled={busy}
              onClick={() => {
                if (
                  window.confirm(
                    "Clear every comparison preference in this project?",
                  )
                )
                  review(() => api.resetPreferences(pid));
              }}
            >
              Reset preferences
            </button>
          )}
        </details>
      )}
      {dashboard && analyzed.some((p) => p.ai?.failed.length) && (
        <div className="notice">
          Some optional models were unavailable. Open photo details to see which
          signals are missing. Check model setup and restart before reanalysis.
        </div>
      )}
      {filter === "Similar shots" && similarity && (
        <div className="notice">
          Closest frames to {similarity.source} · {similarity.engine} ·{" "}
          {similarity.matches.length} results by cosine similarity.{" "}
          <button onClick={() => filterTo("All")}>Clear</button>
        </div>
      )}
      {all.length > analyzed.length && (
        <div className="notice">
          {all.length - analyzed.length} photos need analysis.{" "}
          <Link to={base + "/processing"}>Open processing →</Link>
        </div>
      )}
      {dashboard && (
        <div className="panel metrics">
          <div>
            Photos<strong>{all.length}</strong>
          </div>
          <div>
            Analyzed<strong>{analyzed.length}</strong>
          </div>
          <Link to={base + "/duplicates"}>
            Exact groups
            <strong>
              {groups.filter((g) => g.category === "exact").length}
            </strong>
          </Link>
          <Link to={base + "/duplicates"}>
            Near groups
            <strong>
              {groups.filter((g) => g.category === "near").length}
            </strong>
          </Link>
          <div>
            Kept<strong>{kept.length}</strong>
          </div>
        </div>
      )}
      <div className="row my-6">
        <div className="actions">
          {dashboard
            ? Object.keys(choices).map((k) => (
                <button
                  key={k}
                  className={"tab " + (filter === k ? "active" : "")}
                  onClick={() => filterTo(k)}
                >
                  {k}
                  {k === "Trash" ? " (" + deleted.length + ")" : ""}
                </button>
              ))
            : ["All", ...categories].map((k) => (
                <button
                  key={k}
                  className={"tab " + (filter === k ? "active" : "")}
                  onClick={() => filterTo(k)}
                >
                  {names[k as keyof typeof names] || "All groups"}
                </button>
              ))}
        </div>
        {dashboard ? (
          <input
            className="search"
            type="search"
            placeholder="Search filename or folder"
            aria-label="Search photos"
            value={search}
            onChange={(e) => {
              query(e.target.value);
              go(0);
            }}
          />
        ) : (
          pager
        )}
      </div>
      {dashboard ? (
        <>
          {isTrash && (
            <p className="mb-4">
              These local copies remain on disk until you restore them or delete
              the project.
            </p>
          )}
          <div className="gallery">
            {results
              .slice(page * PAGE, (page + 1) * PAGE)
              .map((p) => card(p, recommendations.has(p.id)))}
          </div>
          {!results.length && (
            <div className="panel">
              No photos here yet.{" "}
              {!photos.length && (
                <Link to={base + "/upload"}>Import your first photos →</Link>
              )}
            </div>
          )}
          <div className="flex justify-center my-6">{pager}</div>
        </>
      ) : group ? (
        <>
          <section className="panel">
            <div className="row">
              <h2>
                {names[group.category]} · #{group.id}
              </h2>
              <span className="chip">{members.length} photos</span>
            </div>
            <p className="mt-3">
              {group.category === "burst"
                ? "Same camera model within three seconds."
                : group.category === "exact"
                  ? "100% hash agreement."
                  : group.similarity +
                    "% average hash agreement with the reference. Inspect differences before deciding."}{" "}
              {group.rationale}
            </p>
            <div className="actions mt-5">
              <button
                className="secondary"
                onClick={() => toggle(group.members)}
              >
                {group.members.every((id) => selection.includes(id))
                  ? "Deselect group"
                  : "Select group"}
              </button>
              <button
                className="secondary"
                disabled={busy}
                onClick={() => action("keep", [group.recommended])}
              >
                Keep suggested
              </button>
              <button
                className="secondary"
                disabled={busy}
                onClick={() => action("keep", group.members)}
              >
                Keep all
              </button>
              <button
                className="secondary"
                onClick={() => view(members.slice(0, 2))}
              >
                Compare first two
              </button>
            </div>
          </section>
          <div className="gallery group-gallery">
            {members.map((p) => card(p, group.recommended === p.id))}
          </div>
        </>
      ) : (
        <section className="panel">
          <h2>No matching groups</h2>
          <p className="mt-3">
            Run analysis after imports. Only matching frames appear here.
          </p>
        </section>
      )}
      <p className="small my-5">
        Scores are technical estimates. Inspect each frame before choosing what
        to keep.
      </p>
      {!!chosen.length && (
        <div className="selection row">
          <b>
            {chosen.length} selected ·{" "}
            {bytes(chosen.reduce((s, p) => s + p.file_size, 0))}
          </b>
          <div className="actions">
            <button className="tab" onClick={() => select([])}>
              Clear
            </button>
            {chosen.length === 2 && (
              <button className="secondary" onClick={() => view(chosen)}>
                Compare
              </button>
            )}
            {isTrash ? (
              <button
                className="primary"
                disabled={busy}
                onClick={() => action("restore", selection)}
              >
                Restore selected
              </button>
            ) : (
              <>
                <button
                  className="secondary"
                  disabled={busy}
                  onClick={() => action("keep", selection)}
                >
                  Keep selected
                </button>
                <button
                  className="danger"
                  disabled={busy}
                  onClick={() => confirm(chosen)}
                >
                  <Trash2 size={14} />
                  Review deletion
                </button>
              </>
            )}
          </div>
        </div>
      )}
      {!!trash.length && (
        <Dialog title="Move to Trash?" close={() => !busy && confirm([])}>
          <p>
            {trash.length} local copies ·{" "}
            {bytes(trash.reduce((s, p) => s + p.file_size, 0))}. You can restore
            these from Dashboard → Trash. Space freed now is 0 B. Originals stay
            untouched.
          </p>
          <ul className="filelist">
            {trash.map((p) => (
              <li key={p.id}>
                #{p.id} · {p.relative_path} · {bytes(p.file_size)}{" "}
                {p.kept && "· Kept"}
              </li>
            ))}
          </ul>
          <div className="actions justify-end">
            <button
              className="secondary"
              disabled={busy}
              onClick={() => confirm([])}
            >
              Cancel
            </button>
            <button
              className="danger"
              disabled={busy}
              onClick={() =>
                action(
                  "trash",
                  trash.map((p) => p.id),
                )
              }
            >
              Move to Trash
            </button>
          </div>
        </Dialog>
      )}
      {!!inspect.length && (
        <Dialog
          title={inspect.length > 1 ? "Compare photos" : "Photo details"}
          wide
          close={() => view([])}
        >
          <div
            className={inspect.length === 2 ? "grid gap-5 md:grid-cols-2" : ""}
          >
            {inspect.map((p) => (
              <div key={p.id} className="min-w-0">
                <a href={preview(p, true)} target="_blank" rel="noreferrer">
                  <img
                    className="w-full object-contain max-h-[49vh] bg-black/90 rounded-xl"
                    alt={p.filename}
                    src={preview(p, true)}
                  />
                </a>
                {p.ai && p.status === "analyzed" && !p.trashed && (
                  <div className="panel mt-3">
                    <strong>
                      Review score {p.ai.score ?? "Pending"} / 100
                    </strong>
                    <p className="small">
                      {Object.entries(p.ai.providers)
                        .map(([k, v]) => k + " (" + v + ")")
                        .join(" · ")}
                    </p>
                    {p.ai.faces != null && (
                      <p className="small">
                        {p.ai.faces} detected faces{" "}
                        {p.ai.faces > 0 && (
                          <>
                            · {p.ai.closed} possible closed eyes · Peak smile{" "}
                            {p.ai.smile} · Jaw open {p.ai.jaw_open}
                          </>
                        )}
                      </p>
                    )}
                    <p className="small">
                      {p.ai.nima != null && <>NIMA {p.ai.nima}/10 </>}
                      {p.ai.musiq != null && <>MUSIQ {p.ai.musiq}</>}
                    </p>
                    {!!p.ai.failed.length && (
                      <p>Unavailable: {p.ai.failed.join(", ")}</p>
                    )}
                    {inspect.length === 2 &&
                      inspect.every((v) => v.ai && !v.trashed) && (
                        <button
                          className="secondary mt-2"
                          disabled={busy}
                          onClick={() =>
                            review(() =>
                              api.prefer(
                                pid,
                                p.id,
                                inspect.find((x) => x.id !== p.id)!.id,
                              ),
                            )
                          }
                        >
                          Prefer this frame
                        </button>
                      )}
                    {dashboard &&
                      inspect.length === 1 &&
                      ["clip", "eff", "dino"].some(
                        (k) => p.ai?.providers[k],
                      ) && (
                        <button
                          disabled={busy}
                          className="secondary mt-2"
                          onClick={() =>
                            review(async () => {
                              const res = await api.similar(pid, p.id);
                              resultsFor({ ...res, source: p.filename });
                              filterTo("Similar shots");
                            })
                          }
                        >
                          Find similar
                        </button>
                      )}
                  </div>
                )}
                <div className="row mt-4">
                  <b>
                    #{p.id} · {p.relative_path}
                  </b>
                  <button
                    disabled={busy}
                    className="secondary"
                    onClick={() =>
                      action(
                        p.trashed ? "restore" : p.kept ? "unkeep" : "keep",
                        [p.id],
                      )
                    }
                  >
                    {p.trashed ? "Restore" : p.kept ? "Unmark keep" : "Keep"}
                  </button>
                </div>
                <p className="small my-2">
                  {[
                    p.width + " × " + p.height,
                    bytes(p.file_size),
                    p.camera_model,
                    p.exif_datetime,
                  ]
                    .filter(Boolean)
                    .join(" · ")}
                </p>
                {p.status === "analyzed" ? (
                  <>
                    <strong>
                      Quality estimate {p.quality} / 100 · {p.device}
                      {p.face_count != null && (
                        <span> · Estimated faces {p.face_count}</span>
                      )}
                    </strong>
                    <p className="small">
                      Sharpness {p.sharpness} (55%) · Exposure {p.exposure}{" "}
                      (30%) · Contrast {p.contrast} (15%)
                    </p>
                  </>
                ) : (
                  <p>{p.error || p.status}</p>
                )}
                <details className="small mt-3">
                  <summary>File SHA-256</summary>
                  {p.sha256}
                </details>
              </div>
            ))}
          </div>
        </Dialog>
      )}
    </>
  );
}
