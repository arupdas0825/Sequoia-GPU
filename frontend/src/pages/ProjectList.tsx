import { Dialog } from "../components/Dialog";
import React, { useState, useEffect } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Plus, Calendar, ArrowRight } from "lucide-react";
import { Wedding } from "../types";
import { api } from "../services/api";
import { StatusBadge } from "../components/StatusBadge";
import { Navbar } from "../components/Navbar";
import { SequoiaMark } from "../components/Branding";
import { NewProjectModal } from "../components/NewProjectModal";

export const ProjectList: React.FC = () => {
  const navigate = useNavigate();
  const [weddings, setWeddings] = useState<Wedding[]>([]);
  const [loading, setLoading] = useState(true);
  const [isModalOpen, setIsModalOpen] = useState(false);

  const [deleting, choose] = useState<Wedding | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const remove = async () => {
    if (!deleting || busy) return;
    setBusy(true);
    try {
      await api.remove(deleting.id);
      choose(null);
      fetchWeddings();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };
  const fetchWeddings = () => {
    setLoading(true);
    setError("");
    api
      .getWeddings()
      .then(setWeddings)
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    fetchWeddings();
  }, []);

  const handleProjectCreated = (created: Wedding) => {
    setWeddings([created, ...weddings]);
    setIsModalOpen(false);
    // After a project is successfully created, photo upload becomes available immediately
    navigate(`/projects/${created.id}/upload`);
  };

  return (
    <div className="min-h-screen bg-transparent text-[#242424] dark:text-[#F7F0EB] transition-colors duration-250">
      <Navbar />

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10">
        {/* Page Header */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-8 border-b border-[#C98272]/18 dark:border-[rgba(255,235,225,0.08)] transition-colors duration-250">
          <div>
            <div className="flex items-center gap-2 mb-1">
              <span className="text-[11px] font-mono uppercase tracking-widest text-[#C98272] dark:text-[#D99588] font-semibold">
                Photo Culling Workspace
              </span>
            </div>
            <h1 className="text-3xl sm:text-4xl font-serif font-bold text-[#171717] dark:text-[#F7F0EB] tracking-tight transition-colors duration-250">
              Projects
            </h1>
            <p className="text-sm text-[#8B817B] dark:text-[#91847D] mt-1.5 font-sans max-w-2xl transition-colors duration-250">
              Open a shoot to review your photos, or start a new project.
            </p>
          </div>

          <button
            type="button"
            onClick={() => setIsModalOpen(true)}
            className="btn-rosegold inline-flex items-center gap-2 px-5 py-2.5 rounded-full text-sm shadow-md"
          >
            <Plus className="w-4 h-4 stroke-[2.5]" />
            New Project
          </button>
        </div>

        {/* Loading / Empty State / Project Cards Grid */}
        {error && !deleting ? (
          <div className="notice">
            {error} <button onClick={fetchWeddings}>Retry</button>
          </div>
        ) : loading ? (
          <div className="py-24 text-center text-[#8B817B] dark:text-[#91847D]">
            <div className="w-9 h-9 mx-auto border-2 border-[#C98272] dark:border-[#D99588] border-t-transparent rounded-full animate-spin mb-3"></div>
            <span className="text-xs font-mono">
              Loading projects from Sequoia database...
            </span>
          </div>
        ) : weddings.length === 0 ? (
          <div className="mt-14 p-12 text-center sequoia-card max-w-xl mx-auto border border-[#C98272]/25 dark:border-[rgba(255,235,225,0.08)] shadow-sequoia-md dark:shadow-sequoia-dark-md">
            <div className="w-16 h-16 mx-auto mb-4 flex items-center justify-center">
              <SequoiaMark size="lg" />
            </div>
            <h3 className="text-2xl font-serif font-bold text-[#171717] dark:text-[#F7F0EB] transition-colors duration-250">
              No Projects Yet
            </h3>
            <p className="text-sm text-[#5A524E] dark:text-[#C7BBB4] mt-2 leading-relaxed max-w-md mx-auto transition-colors duration-250">
              Import a folder, compare similar shots and keep your favorites.
              Your originals stay untouched.
            </p>
            <button
              type="button"
              onClick={() => setIsModalOpen(true)}
              className="mt-6 btn-rosegold inline-flex items-center gap-2 px-6 py-2.5 rounded-full text-xs font-semibold shadow-md"
            >
              <Plus className="w-4 h-4 stroke-[2.5]" />
              Create Project
            </button>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 mt-8">
            {weddings.map((project) => (
              <div
                key={project.id}
                className="sequoia-card sequoia-card-hover rounded-3xl overflow-hidden flex flex-col group border border-[#C98272]/18 dark:border-[rgba(255,235,225,0.08)]"
              >
                {/* Card Top Banner */}
                <div className="relative h-44 bg-gradient-to-br from-[#FDF4F1] via-[#F7D8D5]/30 to-[#FCF7F2] dark:from-[#2B2623] dark:via-[#201D1B] dark:to-[#181614] overflow-hidden border-b border-[#C98272]/15 dark:border-[rgba(255,235,225,0.08)] transition-colors duration-250">
                  {project.cover && (
                    <img
                      src={
                        "/api/projects/" +
                        project.id +
                        "/photos/" +
                        project.cover
                      }
                      loading="lazy"
                      className="w-full h-full object-cover"
                      alt=""
                    />
                  )}
                  <div className="absolute inset-0 bg-gradient-to-t from-white/90 via-white/20 to-transparent dark:from-[#24201E]/95 dark:via-[#24201E]/30 dark:to-transparent z-10 transition-colors duration-250" />

                  <div className="absolute top-3.5 right-3.5 z-20">
                    <StatusBadge
                      type={
                        project.status === "Ready"
                          ? "ready"
                          : project.status === "Processing"
                            ? "processing"
                            : "uploading"
                      }
                      label={project.status}
                    />
                  </div>

                  <div className="absolute bottom-3.5 left-5 right-5 z-20">
                    <h3 className="truncate text-xl font-serif font-bold text-[#171717] dark:text-[#F7F0EB] tracking-tight group-hover:text-[#9C5549] dark:group-hover:text-[#D99588] transition-colors">
                      {project.name}
                    </h3>
                    <div className="flex items-center gap-2 text-xs text-[#8B817B] dark:text-[#91847D] mt-1 font-medium">
                      <Calendar className="w-3.5 h-3.5 text-[#C98272] dark:text-[#D99588]" />
                      <span>{project.event_date || "No date set"}</span>
                    </div>
                  </div>
                </div>

                {/* Card Body */}
                <div className="p-5 flex-1 flex flex-col justify-between bg-white/70 dark:bg-[#24201E]/80 transition-colors duration-250">
                  <div className="grid grid-cols-2 gap-3 mb-5">
                    <div className="p-3 rounded-2xl bg-[#FFF9F5] dark:bg-[#1C1917] border border-[#C98272]/15 dark:border-[rgba(255,235,225,0.06)] shadow-sm transition-colors duration-250">
                      <span className="text-[10px] uppercase font-mono text-[#8B817B] dark:text-[#91847D] block">
                        Total Photos
                      </span>
                      <span className="truncate text-xl font-serif font-bold text-[#171717] dark:text-[#F7F0EB] mt-0.5 block transition-colors duration-250">
                        {project.photo_count.toLocaleString()}
                      </span>
                    </div>
                    <div className="p-3 rounded-2xl bg-[#FFF9F5] dark:bg-[#1C1917] border border-[#C98272]/15 dark:border-[rgba(255,235,225,0.06)] shadow-sm transition-colors duration-250">
                      <span className="text-[10px] uppercase font-mono text-[#8B817B] dark:text-[#91847D] block">
                        Analyzed
                      </span>
                      <span className="truncate text-xl font-serif font-bold text-[#9C5549] dark:text-[#D99588] mt-0.5 block transition-colors duration-250">
                        {project.processed_count.toLocaleString()}
                      </span>
                    </div>
                  </div>

                  {/* Direct Action Links */}
                  <div className="flex items-center gap-2.5 pt-3 border-t border-[#C98272]/15 dark:border-[rgba(255,235,225,0.08)] transition-colors duration-250">
                    <Link
                      to={`/projects/${project.id}/dashboard`}
                      className="flex-1 py-2.5 px-4 rounded-full btn-rosegold text-xs flex items-center justify-center gap-1.5"
                    >
                      <span>Open Dashboard</span>
                      <ArrowRight className="w-3.5 h-3.5" />
                    </Link>
                    <Link
                      to={`/projects/${project.id}/upload`}
                      className="py-2.5 px-4 rounded-full btn-secondary text-xs"
                    >
                      Upload
                    </Link>
                  </div>
                  <button
                    className="danger-link mt-4 self-start"
                    onClick={() => choose(project)}
                  >
                    Delete Project
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </main>

      {deleting && (
        <Dialog
          title="Delete Project?"
          close={() => {
            if (!busy) {
              choose(null);
              setError("");
            }
          }}
        >
          <p>
            This permanently removes <b>{deleting.name}</b>, including all local
            copies, Trash, selections and analysis. Running analysis will stop.
            Your original files stay in place.
          </p>
          {error && <div className="notice">{error}</div>}
          <div className="actions mt-6 justify-end">
            <button
              className="secondary"
              disabled={busy}
              onClick={() => {
                choose(null);
                setError("");
              }}
            >
              Cancel
            </button>
            <button className="danger" disabled={busy} onClick={remove}>
              {busy ? "Cleaning up…" : "Delete Project"}
            </button>
          </div>
        </Dialog>
      )}
      <NewProjectModal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        onSuccess={handleProjectCreated}
      />
    </div>
  );
};
