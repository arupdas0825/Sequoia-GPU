import { useEffect, useState } from "react";
import { Link, NavLink } from "react-router-dom";
import { Moon, Sun, Cpu } from "lucide-react";
import { SequoiaMark, SequoiaWordmark } from "./Branding";
import { useTheme } from "../context/ThemeContext";
import { api } from "../services/api";
import type { GPU } from "../types";

export function Navbar({ pid }: { pid?: number }) {
  const { theme, toggleTheme } = useTheme();
  const [gpu, set] = useState<GPU | null>();
  useEffect(() => {
    let active = true;
    const refresh = () =>
      api
        .gpu()
        .then((v) => active && set(v))
        .catch(() => active && set(null));
    refresh();
    const timer = setInterval(refresh, 10000);
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, []);
  return (
    <header className="mast">
      <div className="mast-inner">
        <Link to="/" className="flex items-center gap-3">
          <SequoiaMark size="sm" />
          <SequoiaWordmark />
        </Link>
        <nav>
          <NavLink to="/">Projects</NavLink>
          {pid ? (
            Object.entries({
              dashboard: "Dashboard",
              upload: "Upload",
              processing: "Processing",
              review: "Group Review",
              duplicates: "Duplicates",
            }).map(([key, value]) => (
              <NavLink key={key} to={"/projects/" + pid + "/" + key}>
                {value}
              </NavLink>
            ))
          ) : (
            <NavLink to="/upload">Upload</NavLink>
          )}
          <NavLink to="/benchmark" state={{ pid }}>
            CUDA Benchmarks
          </NavLink>
        </nav>
        <div className="actions ml-auto">
          <span className="chip" title={gpu?.reason || gpu?.name || ""}>
            <Cpu size={14} />
            {gpu === undefined
              ? "Checking…"
              : !gpu
                ? "Offline"
                : gpu.available
                  ? "CUDA" +
                    (gpu.utilization != null
                      ? " · " + gpu.utilization + "%"
                      : "")
                  : "CPU mode"}
          </span>
          <button
            onClick={toggleTheme}
            aria-label="Switch theme"
            className="icon"
          >
            {theme === "light" ? <Moon size={17} /> : <Sun size={17} />}
          </button>
        </div>
      </div>
    </header>
  );
}
