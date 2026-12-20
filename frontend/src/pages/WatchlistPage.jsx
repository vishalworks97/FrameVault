import { Bookmark, Clock, Film, Star, Trash2 } from "lucide-react";
import { useEffect } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export default function WatchlistPage() {
  const { user, watchlist, toggleWatchlist, refreshWatchlist } = useAuth();
  const navigate = useNavigate();

  useEffect(() => {
    if (user?.userId) {
      refreshWatchlist(user);
    }
  }, [user, refreshWatchlist]);

  if (!user) {
    return (
      <div className="mx-auto max-w-xl px-4 py-24 text-center">
        <div className="rounded-3xl border border-ink-950/10 dark:border-white/10 bg-white dark:bg-ink-900 p-10 shadow-editorial">
          <Bookmark className="mx-auto h-10 w-10 text-vermilion-500" />
          <h1 className="mt-4 font-display text-3xl font-bold text-ink-950 dark:text-white">
            Your Personal Vault
          </h1>
          <p className="mt-2 text-sm text-ink-500 dark:text-zinc-400">
            Sign in to save films, track total watchtime, and organize your queue in FrameVault.
          </p>
          <div className="mt-6 flex justify-center gap-3">
            <Link
              to="/login"
              className="rounded-full bg-vermilion-500 px-6 py-2.5 text-sm font-bold text-white"
            >
              Sign In
            </Link>
            <Link
              to="/signup"
              className="rounded-full border border-ink-950/15 dark:border-white/15 px-6 py-2.5 text-sm font-semibold"
            >
              Create Account
            </Link>
          </div>
        </div>
      </div>
    );
  }

  const totalMinutes = watchlist.reduce((acc, m) => acc + (m.runtime || 0), 0);
  const hours = Math.floor(totalMinutes / 60);
  const mins = totalMinutes % 60;
  const rated = watchlist.filter((m) => m.averageRating > 0);
  const avgScore =
    rated.length > 0
      ? (rated.reduce((acc, m) => acc + m.averageRating, 0) / rated.length).toFixed(1)
      : "—";

  const genreCounts = {};
  for (const m of watchlist) {
    for (const g of m.genres || []) {
      genreCounts[g] = (genreCounts[g] || 0) + 1;
    }
  }
  const topGenre =
    Object.entries(genreCounts).sort((a, b) => b[1] - a[1])[0]?.[0] || "—";

  return (
    <div className="mx-auto max-w-7xl px-4 py-10 pb-20 sm:px-6 lg:px-8">
      <div className="mb-8 flex flex-col gap-6 md:flex-row md:items-end md:justify-between">
        <div>
          <p className="text-xs font-bold uppercase tracking-widest text-vermilion-500">
            Personal Collection
          </p>
          <h1 className="font-display text-4xl font-bold text-ink-950 dark:text-white mt-1">
            {user.username}&apos;s Vault
          </h1>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          <div className="rounded-2xl border border-ink-950/10 dark:border-white/10 bg-white dark:bg-ink-900 px-4 py-3 text-center">
            <p className="text-[10px] font-bold uppercase tracking-wider text-ink-500 dark:text-zinc-400">
              Films
            </p>
            <p className="text-xl font-bold text-ink-950 dark:text-white tabular-nums">
              {watchlist.length}
            </p>
          </div>
          <div className="rounded-2xl border border-ink-950/10 dark:border-white/10 bg-white dark:bg-ink-900 px-4 py-3 text-center">
            <p className="text-[10px] font-bold uppercase tracking-wider text-ink-500 dark:text-zinc-400">
              Watchtime
            </p>
            <p className="text-xl font-bold text-vermilion-500 tabular-nums">
              {hours}h {mins}m
            </p>
          </div>
          <div className="rounded-2xl border border-ink-950/10 dark:border-white/10 bg-white dark:bg-ink-900 px-4 py-3 text-center">
            <p className="text-[10px] font-bold uppercase tracking-wider text-ink-500 dark:text-zinc-400">
              Avg Score
            </p>
            <p className="text-xl font-bold text-ink-950 dark:text-white tabular-nums">{avgScore}</p>
          </div>
          <div className="rounded-2xl border border-ink-950/10 dark:border-white/10 bg-white dark:bg-ink-900 px-4 py-3 text-center">
            <p className="text-[10px] font-bold uppercase tracking-wider text-ink-500 dark:text-zinc-400">
              Top Genre
            </p>
            <p className="text-xl font-bold text-ink-950 dark:text-white truncate">{topGenre}</p>
          </div>
        </div>
      </div>

      {watchlist.length === 0 ? (
        <div className="rounded-3xl border border-ink-950/10 dark:border-white/10 bg-white dark:bg-ink-900 p-16 text-center">
          <Film className="mx-auto h-10 w-10 text-ink-500" />
          <p className="mt-4 font-display text-2xl font-bold text-ink-950 dark:text-white">
            Your vault is empty
          </p>
          <p className="mt-2 text-sm text-ink-500 dark:text-zinc-400">
            Browse the archive and tap the bookmark icon on any film to save it here.
          </p>
          <Link
            to="/"
            className="mt-6 inline-block rounded-full bg-vermilion-500 px-6 py-2.5 text-sm font-bold text-white"
          >
            Browse Archive
          </Link>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {watchlist.map((movie) => (
            <div
              key={movie.movieId}
              className="group flex overflow-hidden rounded-2xl border border-ink-950/10 dark:border-white/10 bg-white dark:bg-ink-900 hover:border-vermilion-500/60 transition"
            >
              <div
                onClick={() => navigate(`/movies/${movie.movieId}`)}
                className="w-24 sm:w-32 shrink-0 cursor-pointer overflow-hidden bg-paper-200 dark:bg-ink-800"
              >
                <img
                  src={movie.posterUrl}
                  alt={movie.title}
                  className="h-full w-full object-cover group-hover:scale-105 transition-transform duration-500"
                />
              </div>

              <div className="flex flex-1 flex-col justify-between p-4">
                <div>
                  <div className="flex items-center justify-between gap-2 text-xs text-ink-500 dark:text-zinc-400">
                    <span className="font-bold text-vermilion-500 tabular-nums">
                      {movie.releaseYear}
                    </span>
                    <span className="inline-flex items-center gap-1 font-bold text-ink-950 dark:text-white">
                      <Star className="h-3.5 w-3.5 fill-vermilion-500 text-vermilion-500" />
                      {movie.averageRating > 0 ? movie.averageRating.toFixed(1) : "NR"}
                    </span>
                  </div>

                  <h3
                    onClick={() => navigate(`/movies/${movie.movieId}`)}
                    className="mt-1.5 cursor-pointer font-display text-lg font-bold text-ink-950 dark:text-white hover:text-vermilion-500 line-clamp-2"
                  >
                    {movie.title}
                  </h3>

                  <div className="mt-2 flex flex-wrap items-center gap-2 text-xs text-ink-500 dark:text-zinc-400">
                    {movie.runtime && (
                      <span className="inline-flex items-center gap-1">
                        <Clock className="h-3 w-3" /> {movie.runtime}m
                      </span>
                    )}
                    {movie.genres?.slice(0, 2).map((g) => (
                      <span
                        key={g}
                        className="rounded bg-paper-100 dark:bg-ink-800 px-2 py-0.5 text-[11px]"
                      >
                        {g}
                      </span>
                    ))}
                  </div>
                </div>

                <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-ink-950/10 dark:border-white/10 pt-3">
                  <button
                    onClick={() => navigate(`/movies/${movie.movieId}`)}
                    className="whitespace-nowrap text-xs font-bold text-vermilion-500 hover:underline"
                  >
                    Open Dossier &rarr;
                  </button>
                  <button
                    onClick={() => toggleWatchlist(movie.movieId)}
                    title="Remove from watchlist"
                    className="inline-flex shrink-0 items-center gap-1 whitespace-nowrap rounded-full border border-ink-950/15 dark:border-white/15 px-3 py-1 text-xs font-semibold text-ink-700 dark:text-zinc-300 hover:border-vermilion-500 hover:text-vermilion-500 transition"
                  >
                    <Trash2 className="h-3.5 w-3.5" /> Remove
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
