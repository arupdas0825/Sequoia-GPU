import { useState, useEffect } from "react";
import { Link } from "react-router-dom";
import { Job } from "../types";
import { api } from "../services/api";
export function Processing({ pid }: { pid: number }) {
  const [job, set] = useState<Job | null>();
  const [busy, wait] = useState(false);
  const [error, fail] = useState("");
  const [name, title] = useState("");
  const [total, count] = useState(0);
  useEffect(() => {
    let active = true;
    let timer: number;
    const poll = async () => {
      try {
        const current = await api.job(pid);
        if (active) {
          set(current);
          if (current?.status === "running")
            timer = window.setTimeout(poll, 750);
        }
      } catch (e) {
        if (active) fail((e as Error).message);
      }
    };
    api
      .getWeddings()
      .then((ps) => {
        const p = ps.find((a) => a.id === pid);
        title(p?.name || "");
        count(p?.photo_count || 0);
      })
      .catch((e) => fail(e.message));
    poll();
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [pid, job?.id, job?.status]);
  const running = job?.status === "running";
  const act = async () => {
    wait(true);
    fail("");
    try {
      set(await (running ? api.cancel : api.process)(pid));
    } catch (e) {
      fail((e as Error).message);
    } finally {
      wait(false);
    }
  };
  return (
    <>
      <span className="eyebrow">{name}</span>
      <h1>Processing</h1>
      <section className="panel">
        <div className="row">
          <h2>
            {job
              ? job.stage
              : job === null
                ? "Ready for analysis"
                : "Checking status…"}
          </h2>
          <span className="chip">{total} active photos</span>
        </div>
        <p className="mt-3">
          Measure sharpness, exposure and contrast, then compare hashes and
          capture times. You can leave this page while analysis runs.
        </p>
        {job && (
          <>
            <progress max={job.total} value={job.done} />
            <p aria-live="polite">
              Run #{job.id} · {job.done} of {job.total} checked ·{" "}
              {job.done - job.failed} analyzed · {job.failed} failed
            </p>
            <p className="small mt-2">
              {job.cuda} with CUDA · {job.done - job.failed - job.cuda} on CPU
            </p>
          </>
        )}
        {(error || job?.error) && (
          <div className="notice">
            {error || job?.error}{" "}
            <button onClick={() => location.reload()}>Refresh</button>
          </div>
        )}
        <div className="actions mt-6">
          {running || total ? (
            <button
              className={running ? "secondary" : "primary"}
              disabled={busy || job === undefined}
              onClick={act}
            >
              {running
                ? "Cancel analysis"
                : job
                  ? "Run analysis again"
                  : "Start analysis"}
            </button>
          ) : (
            <Link className="primary" to={"/projects/" + pid + "/upload"}>
              Import photos
            </Link>
          )}
          {!running && job && (
            <>
              <Link
                className="secondary"
                to={"/projects/" + pid + "/dashboard"}
              >
                Dashboard
              </Link>
              <Link
                className="secondary"
                to={"/projects/" + pid + "/duplicates"}
              >
                Review duplicates
              </Link>
              <Link className="secondary" to={"/projects/" + pid + "/review"}>
                Group Review →
              </Link>
            </>
          )}
        </div>
      </section>
    </>
  );
}
