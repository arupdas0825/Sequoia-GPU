import { useState, useRef, useEffect } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Images, FolderOpen, UploadCloud, Plus } from "lucide-react";
import { api, bytes, pathOf, Rejection } from "../services/api";
import { Wedding } from "../types";
import { NewProjectModal } from "../components/NewProjectModal";
import { Dialog } from "../components/Dialog";

type Batch = { key: string; files: File[] };
function batches(files: File[]) {
  const queue: Batch[] = [];
  let size = 0;
  for (const f of files) {
    if (
      !queue.length ||
      queue[queue.length - 1].files.length >= 10 ||
      size + f.size > 64 * 1024 * 1024
    ) {
      queue.push({ key: crypto.randomUUID(), files: [] });
      size = 0;
    }
    queue[queue.length - 1].files.push(f);
    size += f.size;
  }
  return queue;
}
const formats = ".jpg,.jpeg,.png,.webp,.tif,.tiff,.dng,.cr2,.cr3,.arw,.nef";
export function Upload({ pid }: { pid?: number }) {
  const navigate = useNavigate();
  const [projects, setProjects] = useState<Wedding[]>();
  const [error, fail] = useState("");
  const [modal, open] = useState(false);
  const [chooser, choose] = useState(false);
  const files = useRef<HTMLInputElement>(null),
    folder = useRef<HTMLInputElement>(null);
  const queue = useRef<Batch[]>([]),
    stop = useRef(false);
  const [busy, setBusy] = useState(false);
  const [total, setTotal] = useState(0);
  const [stored, setStored] = useState(0);
  const [accepted, setAccepted] = useState(0);
  const [size, setSize] = useState(0);
  const [rejected, setRejected] = useState<Rejection[]>([]);
  const project = projects?.find((p) => p.id === pid);
  useEffect(() => {
    api
      .getWeddings()
      .then((ps) => {
        setProjects(ps);
        if (!ps.length) open(true);
        else if (pid && !ps.some((p) => p.id === pid))
          fail("Project unavailable. Select a project below.");
      })
      .catch((e) => fail(e.message));
    return () => {
      stop.current = true;
    };
  }, [pid]);
  const run = async () => {
    if (!pid) return;
    stop.current = false;
    setBusy(true);
    fail("");
    try {
      while (queue.current.length && !stop.current) {
        const batch = queue.current[0];
        const result = await api.upload(pid, batch.files, batch.key);
        queue.current.shift();
        setStored((n) => n + result.accepted);
        setRejected((old) => old.concat(result.rejected));
      }
    } catch (e) {
      fail((e as Error).message);
    } finally {
      setBusy(false);
    }
  };
  function select(input: HTMLInputElement) {
    const all = Array.from(input.files || []);
    input.value = "";
    if (!all.length) return;
    const valid: File[] = [],
      errors: Rejection[] = [];
    for (const f of all) {
      if (
        !formats
          .split(",")
          .includes(f.name.slice(f.name.lastIndexOf(".")).toLowerCase()) ||
        !f.size ||
        f.size > 256 * 1024 * 1024
      )
        errors.push({
          path: pathOf(f),
          reason: "Unsupported extension, empty or over 256 MiB",
        });
      else valid.push(f);
    }
    setTotal(all.length);
    setSize(all.reduce((a, f) => a + f.size, 0));
    setStored(0);
    setAccepted(valid.length);
    setRejected(errors);
    queue.current = batches(valid);
    run();
  }
  const done = stored + rejected.length;
  return (
    <>
      <div className="row">
        <div>
          <span className="eyebrow">Import</span>
          <h1>Upload photos</h1>
        </div>
        <div className="actions">
          <select
            aria-label="Project"
            value={project?.id || ""}
            disabled={busy}
            onChange={(e) =>
              navigate("/projects/" + e.target.value + "/upload")
            }
          >
            <option value="" disabled>
              Select a project
            </option>
            {projects?.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name} · #{p.id}
              </option>
            ))}
          </select>
          <button
            className="secondary"
            disabled={busy}
            onClick={() => open(true)}
          >
            <Plus size={16} />
            New Project
          </button>
        </div>
      </div>
      {error && (
        <div role="alert" className="notice">
          {error}
        </div>
      )}
      <section className="panel text-center py-12">
        <div className="medallion">
          <UploadCloud size={32} />
        </div>
        <h2>
          {project
            ? project.name
            : projects?.length
              ? "Select a project above"
              : "Create a project first"}
        </h2>
        <p className="my-3">
          Choose individual photos or an entire folder. Sequoia saves a local
          copy of each readable image.
        </p>
        <button
          disabled={!project || busy}
          className="primary my-4"
          onClick={() => choose(true)}
        >
          Upload Photos
        </button>
        <p className="small">
          JPEG · PNG · WebP · TIFF · DNG · CR2 · CR3 · ARW · NEF
        </p>
        <p className="small">
          Up to 256 MiB per file. RAW support depends on the camera.
        </p>
      </section>
      <input
        hidden
        type="file"
        multiple
        ref={files}
        accept={formats}
        onChange={(e) => select(e.target)}
      />
      <input
        hidden
        type="file"
        multiple
        ref={folder}
        {...{ webkitdirectory: "" }}
        onChange={(e) => select(e.target)}
      />
      {chooser && (
        <Dialog title="Upload Photos" close={() => choose(false)}>
          <div className="flex flex-col gap-3">
            <button
              className="secondary"
              onClick={() => {
                choose(false);
                files.current?.click();
              }}
            >
              <Images size={19} />
              Choose photos
            </button>
            <button
              className="secondary"
              onClick={() => {
                choose(false);
                folder.current?.click();
              }}
            >
              <FolderOpen size={19} />
              Choose folder
            </button>
          </div>
        </Dialog>
      )}
      {!!total && (
        <section className="panel" aria-live="polite">
          <div className="row">
            <h2>
              {busy
                ? "Importing…"
                : done === total
                  ? "Import finished"
                  : "Import paused"}
            </h2>
            <span>
              {done} / {total} · {bytes(size)}
            </span>
          </div>
          <progress value={done} max={total} />
          <p>
            {total} discovered · {accepted} passed file checks · {stored} stored
            · {rejected.length} failed
          </p>
          {busy ? (
            <button
              className="secondary mt-4"
              onClick={() => (stop.current = true)}
            >
              Pause after batch
            </button>
          ) : (
            done < total && (
              <button className="secondary mt-4" onClick={run}>
                Retry remaining
              </button>
            )
          )}
          {!!rejected.length && (
            <details className="mt-4">
              <summary>View failed files</summary>
              <ul className="filelist">
                {rejected.map((r, i) => (
                  <li key={i}>
                    {r.path} — {r.reason}
                  </li>
                ))}
              </ul>
            </details>
          )}
        </section>
      )}
      {project && !busy && (stored > 0 || project.photo_count > 0) && (
        <div className="actions justify-end">
          <Link className="secondary" to={"/projects/" + pid + "/dashboard"}>
            View photos
          </Link>
          <Link className="primary" to={"/projects/" + pid + "/processing"}>
            Continue to processing →
          </Link>
        </div>
      )}
      <NewProjectModal
        isOpen={modal}
        onClose={() => open(false)}
        onSuccess={(p) => navigate("/projects/" + p.id + "/upload")}
      />
    </>
  );
}
