import { Bookmark, Check, Clock, Star } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export default function MovieCard({ movie }) {
  const navigate = useNavigate();
  const { user, watchlistIds, pendingWatchlistIds, toggleWatchlist } = useAuth();
  const inWatchlist = watchlistIds.has(movie.movieId);
  const isPending = pendingWatchlistIds.has(movie.movieId);

  const handleWatchlistClick = async (e) => {
    e.stopPropagation();
    if (!user) {
      navigate("/login");
      return;
    }
    try {
      await toggleWatchlist(movie.movieId);
    } catch {
      // Unauthorized errors trigger automatic logout via AuthContext
    }
  };

  return (
    <article
      onClick={() => navigate(`/movies/${movie.movieId}`)}
      className="group flex flex-col overflow-hidden rounded-2xl border border-ink-950/10 dark:border-white/10 bg-white dark:bg-ink-900 transition-all duration-300 hover:-translate-y-1 hover:border-vermilion-500/60 hover:shadow-editorial dark:hover:shadow-editorialDark cursor-pointer"
    >
      {/* Clean Framed Poster */}
      <div className="relative aspect-[2/3] overflow-hidden bg-paper-200 dark:bg-ink-800">
        <img
          src={movie.posterUrl}
          alt={movie.title}
          loading="lazy"
          className="h-full w-full object-cover transition-transform duration-500 group-hover:scale-105"
        />

        {/* Top-left Score Pill */}
        <div className="absolute left-2.5 top-2.5 inline-flex items-center gap-1 rounded-lg bg-ink-950/85 backdrop-blur-md px-2 py-1 text-[11px] font-bold text-white">
          <Star className="h-3 w-3 fill-vermilion-400 text-vermilion-400" />
          <span className="tabular-nums">
            {movie.averageRating > 0 ? movie.averageRating.toFixed(1) : "NR"}
          </span>
        </div>

        {/* Top-right Save Button */}
        <button
          type="button"
          disabled={isPending}
          onClick={handleWatchlistClick}
          aria-label={inWatchlist ? `Remove ${movie.title} from Vault` : `Save ${movie.title} to Vault`}
          title={inWatchlist ? "Remove from Vault" : "Save to Vault"}
          className={`absolute right-2.5 top-2.5 flex h-8 w-8 items-center justify-center rounded-lg border backdrop-blur-md transition disabled:opacity-60 ${
            inWatchlist
              ? "border-vermilion-500 bg-vermilion-500 text-white"
              : "border-white/25 bg-ink-950/75 text-white hover:border-vermilion-400 hover:bg-vermilion-500"
          }`}
        >
          {inWatchlist ? <Check className="h-4 w-4 stroke-[2.5]" /> : <Bookmark className="h-4 w-4" />}
        </button>
      </div>

      {/* Crisp Editorial Footer Block Below Poster */}
      <div className="flex flex-1 flex-col justify-between p-3.5">
        <div>
          <div className="flex items-center justify-between gap-2 text-[11px] font-semibold text-ink-500 dark:text-zinc-400">
            <span className="tabular-nums text-vermilion-500 font-bold">{movie.releaseYear}</span>
            <div className="flex items-center gap-1.5">
              {movie.runtime && (
                <span className="inline-flex items-center gap-0.5 tabular-nums">
                  <Clock className="h-3 w-3" />
                  {movie.runtime}m
                </span>
              )}
              {movie.contentRating && (
                <span className="rounded border border-ink-950/15 dark:border-white/15 px-1.5 py-0.2 text-[10px] font-bold text-ink-700 dark:text-zinc-300">
                  {movie.contentRating}
                </span>
              )}
            </div>
          </div>

          <h3 className="mt-1.5 font-display text-sm font-bold leading-snug text-ink-950 dark:text-white line-clamp-1 group-hover:text-vermilion-500 transition-colors">
            {movie.title}
          </h3>
        </div>

        {movie.genres?.length > 0 && (
          <p className="mt-2 text-[11px] font-medium text-ink-500 dark:text-zinc-400 line-clamp-1">
            {movie.genres.slice(0, 2).join(" / ")}
          </p>
        )}
      </div>
    </article>
  );
}
