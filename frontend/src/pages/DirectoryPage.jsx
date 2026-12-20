import { Clapperboard, Film, Search, Users } from "lucide-react";
import { useEffect, useState } from "react";
import FilmographyModal from "../components/FilmographyModal";
import { api } from "../services/api";

export default function DirectoryPage() {
  const [tab, setTab] = useState("actors");
  const [keyword, setKeyword] = useState("");
  const [debouncedKeyword, setDebouncedKeyword] = useState("");
  const [actors, setActors] = useState([]);
  const [directors, setDirectors] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [selected, setSelected] = useState(null);

  useEffect(() => {
    const timer = setTimeout(() => setDebouncedKeyword(keyword), 200);
    return () => clearTimeout(timer);
  }, [keyword]);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");
    const loader =
      tab === "actors" ? api.getActors(debouncedKeyword) : api.getDirectors(debouncedKeyword);

    loader
      .then((data) => {
        if (!active) return;
        if (tab === "actors") setActors(data);
        else setDirectors(data);
      })
      .catch((err) => {
        if (active) setError(err.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [tab, debouncedKeyword]);

  const items = tab === "actors" ? actors : directors;

  return (
    <div className="mx-auto max-w-7xl px-4 py-10 pb-20 sm:px-6 lg:px-8">
      <div className="mb-8 flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
        <div>
          <p className="text-xs font-bold uppercase tracking-widest text-vermilion-500">
            Talent Vault
          </p>
          <h1 className="font-display text-4xl font-bold text-ink-950 dark:text-white mt-1">
            Cast &amp; Directors
          </h1>
          <p className="mt-2 text-sm text-ink-500 dark:text-zinc-400">
            Explore actors and directors across the FrameVault archive. Select any card to inspect filmography.
          </p>
        </div>

        <div className="inline-flex rounded-full border border-ink-950/10 dark:border-white/10 bg-white dark:bg-ink-900 p-1">
          <button
            onClick={() => setTab("actors")}
            className={`inline-flex items-center gap-2 rounded-full px-4 py-2 text-xs font-bold transition ${
              tab === "actors"
                ? "bg-ink-950 text-white dark:bg-vermilion-500"
                : "text-ink-500 dark:text-zinc-400 hover:text-ink-950 dark:hover:text-white"
            }`}
          >
            <Users className="h-3.5 w-3.5" /> Actors
          </button>
          <button
            onClick={() => setTab("directors")}
            className={`inline-flex items-center gap-2 rounded-full px-4 py-2 text-xs font-bold transition ${
              tab === "directors"
                ? "bg-ink-950 text-white dark:bg-vermilion-500"
                : "text-ink-500 dark:text-zinc-400 hover:text-ink-950 dark:hover:text-white"
            }`}
          >
            <Clapperboard className="h-3.5 w-3.5" /> Directors
          </button>
        </div>
      </div>

      <div className="mb-8 relative max-w-md">
        <Search className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-500 dark:text-zinc-400" />
        <input
          id="talentSearchInput"
          type="text"
          value={keyword}
          onChange={(e) => setKeyword(e.target.value)}
          placeholder={`Search ${tab} by name...`}
          className="w-full rounded-xl border border-ink-950/10 dark:border-white/10 bg-white dark:bg-ink-900 py-2.5 pl-10 pr-4 text-sm text-ink-950 dark:text-white placeholder-ink-500 dark:placeholder-zinc-500 focus:border-vermilion-500 focus:outline-none"
        />
      </div>

      {error ? (
        <div className="rounded-2xl border border-vermilion-500/40 bg-vermilion-500/10 p-8 text-center text-vermilion-500">
          {error}
        </div>
      ) : loading ? (
        <p className="py-16 text-center text-ink-500 dark:text-zinc-400">Loading directory...</p>
      ) : items.length === 0 ? (
        <div className="rounded-2xl border border-ink-950/10 dark:border-white/10 bg-white dark:bg-ink-900 p-14 text-center text-ink-500 dark:text-zinc-400">
          No matching {tab} found.
        </div>
      ) : tab === "actors" ? (
        <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-6">
          {actors.map((actor) => (
            <button
              key={actor.actorId}
              onClick={() => setSelected({ person: actor, role: "actor" })}
              className="group flex flex-col items-center rounded-2xl border border-ink-950/10 dark:border-white/10 bg-white dark:bg-ink-900 p-4 text-center hover:border-vermilion-500/60 hover:-translate-y-0.5 transition"
            >
              <div className="mb-3 h-24 w-24 overflow-hidden rounded-xl border border-ink-950/10 dark:border-white/10 group-hover:border-vermilion-500 transition">
                <img
                  src={actor.photoUrl}
                  alt={actor.fullName}
                  loading="lazy"
                  className="h-full w-full object-cover grayscale group-hover:grayscale-0 transition duration-300"
                />
              </div>
              <h3 className="text-sm font-bold text-ink-950 dark:text-white group-hover:text-vermilion-500 line-clamp-1">
                {actor.fullName}
              </h3>
              <p className="mt-1 text-[11px] font-medium text-ink-500 dark:text-zinc-400">
                {actor.movieCount} {actor.movieCount === 1 ? "film" : "films"}
              </p>
            </button>
          ))}
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4">
          {directors.map((director) => (
            <button
              key={director.directorId}
              onClick={() => setSelected({ person: director, role: "director" })}
              className="group flex items-center gap-4 rounded-2xl border border-ink-950/10 dark:border-white/10 bg-white dark:bg-ink-900 p-4 text-left hover:border-vermilion-500/60 transition"
            >
              <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-vermilion-500/10 text-vermilion-500 group-hover:bg-vermilion-500 group-hover:text-white transition">
                <Film className="h-5 w-5" />
              </div>
              <div className="min-w-0">
                <h3 className="text-sm font-bold text-ink-950 dark:text-white group-hover:text-vermilion-500 truncate">
                  {director.fullName}
                </h3>
                <p className="text-xs text-ink-500 dark:text-zinc-400 mt-0.5">
                  {director.movieCount} {director.movieCount === 1 ? "film directed" : "films directed"}
                </p>
              </div>
            </button>
          ))}
        </div>
      )}

      {selected && (
        <FilmographyModal
          person={selected.person}
          role={selected.role}
          onClose={() => setSelected(null)}
        />
      )}
    </div>
  );
}
