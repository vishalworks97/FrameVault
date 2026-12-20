import { Film, Star, X } from "lucide-react";
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../services/api";

export default function FilmographyModal({ person, role, onClose }) {
  const [movies, setMovies] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const navigate = useNavigate();

  useEffect(() => {
    if (!person) return;
    const prevOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    const handleKeyDown = (e) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", handleKeyDown);

    let active = true;
    setLoading(true);
    setError("");
    const loader =
      role === "director"
        ? api.getDirectorMovies(person.directorId)
        : api.getActorMovies(person.actorId);

    loader
      .then((data) => {
        if (active) setMovies(data);
      })
      .catch((err) => {
        if (active) setError(err.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
      document.body.style.overflow = prevOverflow;
      window.removeEventListener("keydown", handleKeyDown);
    };
  }, [person, role, onClose]);

  if (!person) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex justify-end bg-ink-950/65 backdrop-blur-sm"
      onClick={onClose}
    >
      <aside
        className="relative h-full w-full max-w-xl bg-paper-50 dark:bg-ink-900 border-l border-ink-950/10 dark:border-white/10 shadow-2xl flex flex-col"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between border-b border-ink-950/10 dark:border-white/10 px-6 py-5 bg-white dark:bg-ink-950">
          <div className="flex items-center gap-3.5">
            {person.photoUrl ? (
              <img
                src={person.photoUrl}
                alt={person.fullName}
                className="h-12 w-12 rounded-xl object-cover border border-ink-950/15 dark:border-white/15"
              />
            ) : (
              <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-vermilion-500/10 border border-vermilion-500/25 text-vermilion-500">
                <Film className="h-5 w-5" />
              </div>
            )}
            <div>
              <p className="text-[11px] font-bold uppercase tracking-widest text-vermilion-500">
                {role === "director" ? "Director Filmography" : "Actor Filmography"}
              </p>
              <h2 className="font-display text-xl font-bold text-ink-950 dark:text-white">
                {person.fullName}
              </h2>
            </div>
          </div>
          <button
            onClick={onClose}
            aria-label="Close drawer"
            className="rounded-lg border border-ink-950/10 dark:border-white/10 p-2 text-ink-500 hover:border-vermilion-500 hover:text-vermilion-500 transition"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-6">
          {loading ? (
            <p className="py-12 text-center text-sm text-ink-500 dark:text-zinc-400">
              Loading filmography...
            </p>
          ) : error ? (
            <p className="py-12 text-center text-sm text-vermilion-500">{error}</p>
          ) : movies.length === 0 ? (
            <p className="py-12 text-center text-sm text-ink-500 dark:text-zinc-400">
              No films found in FrameVault.
            </p>
          ) : (
            <div className="space-y-3">
              {movies.map((m) => (
                <div
                  key={m.movieId}
                  onClick={() => {
                    onClose();
                    navigate(`/movies/${m.movieId}`);
                  }}
                  className="group flex items-center gap-4 cursor-pointer rounded-xl border border-ink-950/10 dark:border-white/10 bg-white dark:bg-ink-950 p-3 hover:border-vermilion-500/60 transition"
                >
                  <img
                    src={m.posterUrl}
                    alt={m.title}
                    className="h-20 w-14 shrink-0 rounded-lg object-cover"
                  />
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center gap-2 text-xs text-ink-500 dark:text-zinc-400">
                      <span className="font-bold text-vermilion-500 tabular-nums">
                        {m.releaseYear}
                      </span>
                      {m.runtime && <span>· {m.runtime}m</span>}
                    </div>
                    <p className="mt-0.5 font-display text-base font-bold text-ink-950 dark:text-white truncate group-hover:text-vermilion-500">
                      {m.title}
                    </p>
                    {m.genres?.length > 0 && (
                      <p className="text-xs text-ink-500 dark:text-zinc-400 truncate mt-0.5">
                        {m.genres.join(" / ")}
                      </p>
                    )}
                  </div>
                  <div className="flex items-center gap-1 rounded-lg bg-paper-100 dark:bg-ink-800 px-2.5 py-1 text-xs font-bold text-ink-950 dark:text-white">
                    <Star className="h-3.5 w-3.5 fill-vermilion-500 text-vermilion-500" />
                    {m.averageRating > 0 ? m.averageRating.toFixed(1) : "NR"}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </aside>
    </div>
  );
}
