export interface Wedding {
  id: number;
  name: string;
  event_date: string | null;
  status: string;
  photo_count: number;
  processed_count: number;
  cover: number | null;
}
export interface Photo {
  id: number;
  project_id: number;
  filename: string;
  relative_path: string;
  file_size: number;
  width: number;
  height: number;
  sha256: string;
  camera_model: string | null;
  exif_datetime: string | null;
  sharpness: number | null;
  contrast: number | null;
  exposure: number | null;
  quality: number | null;
  face_count: number | null;
  blurry: boolean | null;
  kept: boolean;
  trashed: boolean;
  device: string | null;
  status: string;
  error: string | null;
}
export interface Group {
  id: number;
  category: "exact" | "near" | "burst" | "visual";
  members: number[];
  recommended: number;
  similarity: number | null;
  rationale: string;
}
export interface Workspace {
  project: Wedding;
  photos: Photo[];
  groups: Group[];
}
export interface Job {
  id: number;
  stage: string;
  status: string;
  total: number;
  done: number;
  failed: number;
  cuda: number;
  error: string | null;
}
export interface GPU {
  available: boolean;
  name: string | null;
  reason: string | null;
  used: number | null;
  total: number | null;
  utilization: number | null;
}
export interface Timing {
  cpu_ms: number;
  cuda_ms: number | null;
  iterations: number;
  resolution: string;
  system: GPU;
}
