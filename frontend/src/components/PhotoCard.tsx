import { Check, Star } from "lucide-react";
import { Photo } from "../types";
import { bytes, preview } from "../services/api";
export function PhotoCard({
  photo: p,
  pick,
  selected,
  toggle,
  inspect,
  keep,
  busy,
  cosine,
}: {
  photo: Photo;
  pick: boolean;
  selected: boolean;
  toggle: () => void;
  inspect: () => void;
  keep: () => void;
  busy: boolean;
  cosine?: number;
}) {
  return (
    <article className={"photo " + (selected ? "selected" : "")}>
      <button
        className="block w-full relative"
        onClick={inspect}
        aria-label={"Inspect " + p.relative_path}
      >
        <img src={preview(p)} loading="lazy" alt={p.filename} />
        {pick && (
          <span className="pick">
            <Star size={13} />
            Suggested
          </span>
        )}
      </button>
      <div className="p-4">
        <label className="flex gap-2 items-center cursor-pointer">
          <input
            type="checkbox"
            checked={selected}
            onChange={toggle}
            aria-label={"Select " + p.relative_path}
          />
          <b className="truncate" title={p.relative_path}>
            {p.filename}
          </b>
        </label>
        <p className="small truncate my-2" title={p.relative_path}>
          {p.width} × {p.height} · {bytes(p.file_size)}
        </p>
        {cosine != null && (
          <p className="small">Cosine similarity {cosine.toFixed(3)}</p>
        )}
        {p.ai?.score != null && (
          <p className="small">
            Review {p.ai.score}/100 {p.ai.closed ? " · Check eyes" : ""}
          </p>
        )}
        <div className="row">
          <button onClick={inspect} className="text-left">
            {p.status === "analyzed" ? (
              <>
                {p.quality} / 100{p.blurry ? " · Soft" : ""}
              </>
            ) : (
              p.status
            )}
          </button>
          <button
            className={"keep " + (p.kept ? "active" : "")}
            disabled={busy}
            onClick={keep}
          >
            {p.trashed ? (
              "Restore"
            ) : p.kept ? (
              <>
                <Check size={13} />
                Kept
              </>
            ) : (
              "Keep"
            )}
          </button>
        </div>
      </div>
    </article>
  );
}
