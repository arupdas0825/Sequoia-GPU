import { useState, useEffect } from "react";
import { useLocation } from "react-router-dom";
import { api } from "../services/api";
import { GPU, Timing } from "../types";
import { Navbar } from "../components/Navbar";
export function Benchmark() {
  const [gpu, set] = useState<GPU>();
  const [error, fail] = useState("");
  const [busy, wait] = useState(false);
  const [timing, result] = useState<Timing>();
  useEffect(() => {
    api
      .gpu()
      .then(set)
      .catch((e) => fail(e.message));
  }, []);
  async function run() {
    wait(true);
    fail("");
    result(undefined);
    try {
      const t = await api.benchmark();
      set(t.system);
      result(t);
    } catch (e) {
      fail((e as Error).message);
    } finally {
      wait(false);
    }
  }
  return (
    <>
      <Navbar pid={useLocation().state?.pid} />
      <main className="studio">
        <span className="eyebrow">Local hardware</span>
        <h1>CUDA Benchmarks</h1>
        <div className="panel">
          <h2>
            {gpu ? (gpu.available ? gpu.name : "CPU mode") : "Checking CUDA…"}
          </h2>
          <p className="my-3">
            {gpu?.reason}{" "}
            {gpu?.used != null &&
              gpu.total != null &&
              "VRAM " + gpu.used + " / " + gpu.total + " MiB"}
          </p>
          <p>
            Time grayscale conversion, Laplacian filtering and histogram
            generation together on the same synthetic RGB frame. CUDA timings
            include allocation and transfers.
          </p>
          <button className="primary mt-6" disabled={busy} onClick={run}>
            {busy ? "Measuring…" : "Run benchmark"}
          </button>
          {error && <div className="notice">{error}</div>}
        </div>
        {timing && (
          <div className="panel">
            <h2>
              {timing.resolution} · {timing.iterations} iterations
            </h2>
            <p className="my-3">Average time per frame</p>
            <div className="metrics">
              <div>
                CPU<strong>{timing.cpu_ms} ms</strong>
              </div>
              <div>
                CUDA
                <strong>
                  {timing.cuda_ms == null
                    ? "Unavailable"
                    : timing.cuda_ms + " ms"}
                </strong>
              </div>
              {!!timing.cuda_ms && (
                <div>
                  Speedup
                  <strong>
                    {(timing.cpu_ms / timing.cuda_ms).toFixed(2)}×
                  </strong>
                </div>
              )}
            </div>
          </div>
        )}
      </main>
    </>
  );
}
