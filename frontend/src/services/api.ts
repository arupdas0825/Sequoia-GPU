import type { Wedding, Workspace, Job, GPU, Timing, Photo } from "../types";
export type Action = "keep" | "unkeep" | "trash" | "restore";
export type Rejection = { path: string; reason: string };
async function request<T>(
  url: string,
  method = "GET",
  data?: unknown,
): Promise<T> {
  let response: Response;
  const form = data instanceof FormData;
  try {
    response = await fetch("/api" + url, {
      method,
      headers: data && !form ? { "Content-Type": "application/json" } : {},
      body: form ? data : JSON.stringify(data),
    });
  } catch {
    throw new Error("Cannot reach Sequoia. Check the local service and retry.");
  }
  const result = await response.json().catch(() => undefined);
  if (!response.ok || result === undefined)
    throw new Error(
      typeof result?.detail === "string"
        ? result.detail
        : "Request failed. Check your input and the local service.",
    );
  return result;
}
export const api = {
  similar: (pid: number, id: number) =>
    request<{ engine: string; matches: { id: number; cosine: number }[] }>(
      `/projects/${pid}/similar/${id}`,
    ),
  prefer: (pid: number, winner: number, other: number) =>
    request(
      `/projects/${pid}/preferences?winner=${winner}&other=${other}`,
      "POST",
    ),
  resetPreferences: (pid: number) =>
    request(`/projects/${pid}/preferences`, "DELETE"),
  getWeddings: () => request<Wedding[]>("/projects"),
  createWedding: (name: string, event_date: string) =>
    request<Wedding>("/projects", "POST", {
      name,
      event_date: event_date || null,
    }),
  remove: (pid: number) =>
    request("/projects/" + pid + "?confirm=true", "DELETE"),
  workspace: (pid: number) => request<Workspace>("/projects/" + pid),
  upload: (pid: number, files: File[], key: string) => {
    const data = new FormData();
    data.append("info", JSON.stringify({ key, paths: files.map(pathOf) }));
    files.forEach((file) => data.append("files", file, file.name));
    return request<{ accepted: number; rejected: Rejection[] }>(
      "/projects/" + pid + "/upload",
      "POST",
      data,
    );
  },
  job: (pid: number) => request<Job | null>("/projects/" + pid + "/status"),
  process: (pid: number) =>
    request<Job>("/projects/" + pid + "/process", "POST"),
  cancel: (pid: number) => request<Job>("/projects/" + pid + "/cancel", "POST"),
  selection: (pid: number, action: Action, photo_ids: number[]) =>
    request(
      "/projects/" +
        pid +
        "/selection" +
        (action === "trash" ? "?confirm=true" : ""),
      "POST",
      { action, photo_ids },
    ),
  gpu: () => request<GPU>("/system/gpu"),
  benchmark: () => request<Timing>("/system/benchmark", "POST"),
};
export const pathOf = (file: File) => file.webkitRelativePath || file.name;
export const preview = (p: Photo, large = false) =>
  "/api/projects/" + p.project_id + "/photos/" + p.id + "?large=" + large;
export const bytes = (n: number) =>
  n < 1024
    ? n + " B"
    : n < 1048576
      ? (n / 1024).toFixed(1) + " KiB"
      : (n / 1048576).toFixed(1) + " MiB";
