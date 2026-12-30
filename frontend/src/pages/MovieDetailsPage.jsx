import { ArrowLeft, Bookmark, ChevronDown, History, MessageSquare, RefreshCw, Check, Clock, Edit3, Film, Star, Trash2 } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import FilmographyModal from "../components/FilmographyModal";
import { useAuth } from "../context/AuthContext";
import { api, apiFetch } from "../services/api";

function CatalogActivity() {
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [version, setVersion] = useState(0);
  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");
    apiFetch("/movies/activity")
      .then(data => { if (active) setResult(data); })
      .catch(() => { if (active) setError("Could not load catalog activity."); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [version]);

  return (
    <div className="mt-3 border-t border-ink-950/10 pt-3 dark:border-white/10">
      <div className="flex items-center justify-between gap-3 text-xs text-ink-500 dark:text-zinc-400">
        <span>Latest changes across the archive</span>
        <button type="button" disabled={loading} onClick={() => setVersion(v => v + 1)}
          className="inline-flex items-center gap-1 font-semibold hover:text-vermilion-500">
          <RefreshCw className={`h-3 w-3 ${loading ? "animate-spin" : ""}`} />
          Refresh
        </button>
      </div>
      <div role="status" className="mt-2 text-sm">
        {error || (loading ? "Loading activity…" :
          !result?.available ? "Catalog history is available when the server uses MySQL." :
          !result.events.length ? "No movies have been added or removed since tracking began." : null)}
      </div>
      {!error && result?.available && (
        <ol className="divide-y divide-ink-950/10 dark:divide-white/10">
          {result.events.map(row => (
            <li key={row.id} className="flex flex-wrap items-baseline gap-x-3 gap-y-1 py-2 text-sm">
              <span className={row.event === "ADDED" ? "font-semibold text-emerald-700 dark:text-emerald-400" : "font-semibold text-red-700 dark:text-red-400"}>
                {row.event === "ADDED" ? "Added" : "Removed"}
              </span>
              <span className="min-w-0 flex-1 break-words">{row.title} ({row.year})</span>
              <span className="text-xs tabular-nums text-ink-500 dark:text-zinc-400">{row.time}</span>
            </li>
          ))}
        </ol>
      )}
    </div>
  );
}

function AudienceInsights({ data }) {
  const { ratings, ranking, reviews, watchlists } = data;
  const bands = [
    ["8–10", ratings.high, "bg-vermilion-500"],
    ["5 to <8", ratings.mid, "bg-amber-500"],
    ["1 to <5", ratings.low, "bg-slate-400"],
  ];
  return (
    <div className="grid gap-5 border-b border-ink-950/10 pb-4 mb-3 sm:grid-cols-2 dark:border-white/10">
      <section>
        <h3 className="flex items-center gap-2 text-sm font-bold">
          <MessageSquare className="h-4 w-4 text-vermilion-500" />
          {reviews} {reviews === 1 ? "review" : "reviews"}
        </h3>
        {reviews > 0 ? (
          <>
            <p className="my-2 text-xs text-ink-500 dark:text-zinc-300">
              <strong className="text-base text-ink-950 dark:text-white">{ratings.highPercent}%</strong>
              {" rated 8 or higher · Average "}{ratings.average.toFixed(2)}/10
            </p>
            {bands.map(([label, total, color]) => (
              <div key={label} className="mt-1.5 flex items-center gap-2 text-xs tabular-nums">
                <span className="w-12">{label}</span>
                <div aria-hidden="true" className="h-2 flex-1 overflow-hidden rounded-full bg-ink-950/10 dark:bg-white/10">
                  <div className={`h-full rounded-full ${color}`} style={{ width: `${100 * total / reviews}%` }} />
                </div>
                <span className="w-8 text-right font-semibold">{total}</span>
              </div>
            ))}
          </>
        ) : <p className="mt-2 text-sm text-ink-500 dark:text-zinc-300">No ratings yet.</p>}
      </section>
      <section className="sm:border-l sm:border-ink-950/10 sm:pl-5 dark:sm:border-white/10">
        <h3 className="flex items-center gap-2 text-sm font-bold">
          <Bookmark className="h-4 w-4 text-vermilion-500" />
          {watchlists} {watchlists === 1 ? "watchlist" : "watchlists"}
        </h3>
        <p className="mt-2 text-sm tabular-nums">
          {watchlists > 0 ? (
            <>{ranking.tied > 1 ? "Tied at " : "Ranked "}
              <strong className="text-xl">#{ranking.rank}</strong> of {ranking.movies} films</>
          ) : "No one has saved this film yet."}
        </p>
        <p className="mt-1 text-xs text-ink-500 dark:text-zinc-300">
          Catalog average · {ranking.average.toFixed(2)} saves per film
        </p>
        {watchlists > 0 && ranking.tied > 1 && (
          <p className="mt-1 text-xs text-ink-500 dark:text-zinc-300">{ranking.tied} films share this rank.</p>
        )}
      </section>
    </div>
  );
}

function MovieCommunity({ movieId, reviewCount, inWatchlist }) {
  const [counts, setCounts] = useState(null);
  const [failed, setFailed] = useState(false);
  const [version, setVersion] = useState(0);
  const [open, setOpen] = useState(false);
  useEffect(() => {
    let active = true;
    setFailed(false);
    setCounts(null);
    apiFetch(`/movies/${movieId}/counts`)
      .then(data => {
        if (!data.ratings || !data.ranking) throw new Error("Missing audience data");
        if (active) setCounts(data);
      })
      .catch(() => { if (active) setFailed(true); });
    return () => { active = false; };
  }, [movieId, reviewCount, inWatchlist, version]);


  return (
    <section aria-label="Movie community and catalog activity"
      className="rounded-2xl border border-ink-950/10 bg-white p-4 dark:border-white/10 dark:bg-ink-950">
      <div aria-live="polite">
        {counts ? <AudienceInsights data={counts} /> : !failed && (
          <p className="mb-3 text-sm">Loading ratings and watchlist rank…</p>
        )}
      </div>
      <div className="flex items-center justify-between gap-3">
        <button type="button" aria-expanded={open} onClick={() => setOpen(v => !v)}
          className="inline-flex items-center gap-1 text-xs font-bold hover:text-vermilion-500">
          <History className="h-4 w-4" /> Recent catalog activity
          <ChevronDown className={`h-4 w-4 transition-transform ${open ? "rotate-180" : ""}`} />
        </button>
      </div>
      {failed && <p role="alert" className="mt-2 text-xs">Ratings and watchlist rank unavailable.{" "}
        <button type="button" className="underline" onClick={() => setVersion(v => v + 1)}>Retry</button>
      </p>}
      {open && <CatalogActivity />}
    </section>
  );
}

export default function MovieDetailsPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { user, watchlistIds, pendingWatchlistIds, toggleWatchlist, refreshWatchlist } = useAuth();

  const [details, setDetails] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [rating, setRating] = useState(8.5);
  const [comment, setComment] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [reviewError, setReviewError] = useState("");

  const [editingId, setEditingId] = useState(null);
  const [editRating, setEditRating] = useState(8.5);
  const [editComment, setEditComment] = useState("");
  const [editError, setEditError] = useState("");
  const [savingEdit, setSavingEdit] = useState(false);
  const [deletingId, setDeletingId] = useState(null);

  const [modalTarget, setModalTarget] = useState(null);

  const loadDetails = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const data = await api.getMovieDetails(id);
      setDetails(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => {
    loadDetails();
  }, [loadDetails]);

  if (loading) {
    return (
      <div className="mx-auto max-w-6xl px-4 py-20 text-center text-ink-500 dark:text-zinc-400">
        Opening film dossier...
      </div>
    );
  }

  if (error || !details) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-20 text-center">
        <p className="text-xl font-bold text-vermilion-500">{error || "Movie not found"}</p>
        <Link
          to="/"
          className="mt-6 inline-block rounded-full bg-vermilion-500 px-5 py-2 text-sm font-bold text-white"
        >
          Back to Archive
        </Link>
      </div>
    );
  }

  const { movie, actors, directors, genres, reviews, averageRating, reviewCount } = details;
  const inWatchlist = watchlistIds.has(movie.movieId);
  const watchlistPending = pendingWatchlistIds.has(movie.movieId);
  const userHasReviewed = user ? reviews.some((r) => r.userId === user.userId) : false;

  const handleToggleWatchlist = async () => {
    if (watchlistPending) return;
    if (!user) {
      navigate("/login");
      return;
    }
    try {
      await toggleWatchlist(movie.movieId);
    } catch (err) {
      setReviewError(err.message);
    }
  };

  const handleReviewSubmit = async (e) => {
    e.preventDefault();
    if (!user) {
      navigate("/login");
      return;
    }
    if (!comment.trim()) {
      setReviewError("Please write a review comment before publishing.");
      return;
    }
    setReviewError("");
    setSubmitting(true);
    try {
      await api.addReview(user.userId, movie.movieId, Number(rating), comment.trim());
      setComment("");
      await Promise.all([loadDetails(), refreshWatchlist()]);
    } catch (err) {
      setReviewError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const startEdit = (rev) => {
    setReviewError("");
    setEditError("");
    setEditingId(rev.reviewId);
    setEditRating(rev.rating);
    setEditComment(rev.comment);
  };

  const handleSaveEdit = async (reviewId) => {
    if (!editComment.trim()) {
      setEditError("Review comment cannot be empty.");
      return;
    }
    setEditError("");
    setSavingEdit(true);
    try {
      await api.updateReview(reviewId, Number(editRating), editComment.trim());
      setEditingId(null);
      await Promise.all([loadDetails(), refreshWatchlist()]);
    } catch (err) {
      setEditError(err.message);
    } finally {
      setSavingEdit(false);
    }
  };

  const handleDeleteReview = async (reviewId) => {
    setReviewError("");
    setDeletingId(reviewId);
    try {
      await api.deleteReview(reviewId);
      await Promise.all([loadDetails(), refreshWatchlist()]);
    } catch (err) {
      setReviewError(err.message);
    } finally {
      setDeletingId(null);
    }
  };

  return (
    <div className="min-h-screen pb-20">
      {/* Dossier Header */}
      <section className="border-b border-ink-950/10 dark:border-white/10 bg-paper-50 dark:bg-ink-900">
        <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6 lg:px-8">
          <button
            onClick={() => navigate(-1)}
            className="mb-8 inline-flex items-center gap-2 rounded-full border border-ink-950/15 dark:border-white/15 bg-white dark:bg-ink-950 px-4 py-1.5 text-xs font-semibold text-ink-800 dark:text-zinc-200 hover:border-vermilion-500 hover:text-vermilion-500 transition"
          >
            <ArrowLeft className="h-3.5 w-3.5" /> Back to Archive
          </button>

          <div className="grid grid-cols-1 gap-10 md:grid-cols-12">
            <div className="md:col-span-4">
              <div className="overflow-hidden rounded-2xl border border-ink-950/10 dark:border-white/15 bg-white dark:bg-ink-950 p-2 shadow-editorial dark:shadow-editorialDark">
                <img
                  src={movie.posterUrl}
                  alt={movie.title}
                  className="w-full h-auto rounded-xl object-cover"
                />
              </div>
            </div>

            <div className="md:col-span-8 flex flex-col justify-center space-y-5">
              <div className="flex flex-wrap items-center gap-2">
                {genres.map((g) => (
                  <button
                    key={g.genreId}
                    onClick={() => navigate(`/?genreId=${g.genreId}`)}
                    className="rounded-full border border-vermilion-500/30 bg-vermilion-500/10 px-3 py-1 text-xs font-bold text-vermilion-500 hover:bg-vermilion-500 hover:text-white transition"
                  >
                    {g.genreName}
                  </button>
                ))}
              </div>

              <h1 className="font-display text-4xl font-bold text-ink-950 dark:text-white sm:text-5xl">
                {movie.title}
              </h1>

              {/* Specs Strip */}
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 rounded-2xl border border-ink-950/10 dark:border-white/10 bg-white dark:bg-ink-950 p-4">
                <div>
                  <p className="text-[10px] font-bold uppercase tracking-wider text-ink-500 dark:text-zinc-400">
                    Vault Score
                  </p>
                  <p className="mt-1 flex items-center gap-1.5 text-lg font-bold text-ink-950 dark:text-white tabular-nums">
                    <Star className="h-4 w-4 fill-vermilion-500 text-vermilion-500" />
                    {averageRating > 0 ? averageRating.toFixed(1) : "NR"}
                  </p>
                </div>
                <div>
                  <p className="text-[10px] font-bold uppercase tracking-wider text-ink-500 dark:text-zinc-400">
                    Release
                  </p>
                  <p className="mt-1 text-lg font-bold text-vermilion-500 tabular-nums">
                    {movie.releaseYear}
                  </p>
                </div>
                <div>
                  <p className="text-[10px] font-bold uppercase tracking-wider text-ink-500 dark:text-zinc-400">
                    Runtime
                  </p>
                  <p className="mt-1 flex items-center gap-1 text-lg font-bold text-ink-950 dark:text-white tabular-nums">
                    <Clock className="h-4 w-4 text-ink-500" />
                    {movie.runtime ? `${movie.runtime}m` : "—"}
                  </p>
                </div>
                <div>
                  <p className="text-[10px] font-bold uppercase tracking-wider text-ink-500 dark:text-zinc-400">
                    Rated
                  </p>
                  <p className="mt-1 text-lg font-bold text-ink-950 dark:text-white">
                    {movie.contentRating || "NR"}
                  </p>
                </div>
              </div>

              <MovieCommunity key={movie.movieId} movieId={movie.movieId}
                reviewCount={reviewCount} inWatchlist={inWatchlist} />

              <p className="text-base leading-relaxed text-ink-700 dark:text-zinc-300">
                {movie.description}
              </p>

              {directors.length > 0 && (
                <div className="flex flex-wrap items-center gap-2 text-sm">
                  <span className="font-semibold text-ink-500 dark:text-zinc-400">Directed by:</span>
                  {directors.map((d) => (
                    <button
                      key={d.directorId}
                      onClick={() => setModalTarget({ person: d, role: "director" })}
                      className="inline-flex items-center gap-1.5 rounded-full border border-ink-950/15 dark:border-white/15 bg-white dark:bg-ink-950 px-3.5 py-1 font-bold text-ink-950 dark:text-white hover:border-vermilion-500 hover:text-vermilion-500 transition"
                    >
                      <Film className="h-3.5 w-3.5 text-vermilion-500" />
                      {d.fullName}
                    </button>
                  ))}
                </div>
              )}

              <div className="pt-2">
                <button
                  id="watchlistToggleBtn"
                  disabled={watchlistPending}
                  onClick={handleToggleWatchlist}
                  className={`inline-flex items-center gap-2 rounded-full px-6 py-3 text-sm font-bold transition disabled:opacity-60 ${
                    inWatchlist
                      ? "border border-vermilion-500 bg-vermilion-500/10 text-vermilion-500 hover:bg-vermilion-500 hover:text-white"
                      : "bg-ink-950 dark:bg-vermilion-500 text-white hover:bg-vermilion-500 dark:hover:bg-vermilion-600"
                  }`}
                >
                  {inWatchlist ? <Check className="h-4 w-4" /> : <Bookmark className="h-4 w-4" />}
                  {inWatchlist ? "Remove from Watchlist" : "Add to Watchlist"}
                </button>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Featured Cast */}
      <section className="mx-auto max-w-6xl px-4 py-12 sm:px-6 lg:px-8">
        <div className="mb-6 flex items-baseline justify-between">
          <h2 className="font-display text-2xl font-bold text-ink-950 dark:text-white">
            Featured Cast
          </h2>
          <span className="text-xs font-medium text-ink-500 dark:text-zinc-400">
            Select a cast member to open filmography
          </span>
        </div>
        {actors.length === 0 ? (
          <p className="text-sm text-ink-500 dark:text-zinc-400">No cast members credited.</p>
        ) : (
          <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 md:grid-cols-5 lg:grid-cols-6">
            {actors.map((actor) => (
              <button
                key={actor.actorId}
                onClick={() => setModalTarget({ person: actor, role: "actor" })}
                className="group flex flex-col items-center rounded-2xl border border-ink-950/10 dark:border-white/10 bg-white dark:bg-ink-900 p-4 text-center hover:border-vermilion-500/60 transition"
              >
                <div className="mb-3 h-20 w-20 overflow-hidden rounded-xl border border-ink-950/10 dark:border-white/10 group-hover:border-vermilion-500 transition">
                  <img
                    src={actor.photoUrl}
                    alt={actor.fullName}
                    className="h-full w-full object-cover grayscale group-hover:grayscale-0 transition duration-300"
                  />
                </div>
                <span className="text-sm font-bold text-ink-950 dark:text-white group-hover:text-vermilion-500 line-clamp-2">
                  {actor.fullName}
                </span>
              </button>
            ))}
          </div>
        )}
      </section>

      {/* Critique Studio & Reviews */}
      <section className="mx-auto max-w-6xl px-4 pt-2 sm:px-6 lg:px-8">
        <div className="grid grid-cols-1 gap-10 lg:grid-cols-12">
          <div className="lg:col-span-5">
            <div className="rounded-2xl border border-ink-950/10 dark:border-white/10 bg-white dark:bg-ink-900 p-6">
              <h2 className="font-display text-2xl font-bold text-ink-950 dark:text-white">
                Critique Studio
              </h2>
              <p className="mt-1 text-xs text-ink-500 dark:text-zinc-400">
                One review per member keeps FrameVault scores authentic.
              </p>

              {!user ? (
                <div className="mt-6 rounded-xl border border-ink-950/10 dark:border-white/10 bg-paper-50 dark:bg-ink-950 p-5 text-center">
                  <p className="text-sm text-ink-700 dark:text-zinc-300">
                    Sign in to publish your review.
                  </p>
                  <Link
                    to="/login"
                    className="mt-4 inline-block rounded-full bg-vermilion-500 px-5 py-2 text-sm font-bold text-white"
                  >
                    Sign In to Review
                  </Link>
                </div>
              ) : userHasReviewed ? (
                <div className="mt-6 rounded-xl border border-vermilion-500/30 bg-vermilion-500/10 p-4 text-sm font-medium text-vermilion-600 dark:text-vermilion-400">
                  You have already reviewed this film. Use Edit or Delete on your review card.
                </div>
              ) : (
                <form onSubmit={handleReviewSubmit} className="mt-5 space-y-4">
                  <div>
                    <div className="flex items-center justify-between text-xs font-bold text-ink-700 dark:text-zinc-300 mb-2">
                      <label htmlFor="ratingSlider">Your Score</label>
                      <span className="rounded-lg bg-vermilion-500/15 px-2.5 py-0.5 text-sm font-bold text-vermilion-500 tabular-nums">
                        {Number(rating).toFixed(1)} / 10.0
                      </span>
                    </div>
                    <input
                      id="ratingSlider"
                      type="range"
                      min="1.0"
                      max="10.0"
                      step="0.1"
                      value={rating}
                      onChange={(e) => setRating(e.target.value)}
                      className="w-full accent-vermilion-500 cursor-pointer"
                    />
                  </div>

                  <div>
                    <label
                      htmlFor="commentInput"
                      className="block text-xs font-bold text-ink-700 dark:text-zinc-300 mb-2"
                    >
                      Your Critique
                    </label>
                    <textarea
                      id="commentInput"
                      rows={4}
                      required
                      value={comment}
                      onChange={(e) => setComment(e.target.value)}
                      placeholder="Write your critique on cinematography, pacing, and direction..."
                      className="w-full rounded-xl border border-ink-950/15 dark:border-white/15 bg-paper-50 dark:bg-ink-950 p-3 text-sm text-ink-950 dark:text-white placeholder-ink-500 dark:placeholder-zinc-500 focus:border-vermilion-500 focus:outline-none"
                    />
                  </div>

                  {reviewError && <p className="text-xs text-vermilion-500">{reviewError}</p>}

                  <button
                    type="submit"
                    disabled={submitting}
                    className="w-full rounded-full bg-ink-950 dark:bg-vermilion-500 py-2.5 text-sm font-bold text-white hover:bg-vermilion-500 dark:hover:bg-vermilion-600 transition disabled:opacity-50"
                  >
                    {submitting ? "Publishing..." : "Publish Review"}
                  </button>
                </form>
              )}
            </div>
          </div>

          <div className="lg:col-span-7 space-y-4">
            <h2 className="font-display text-2xl font-bold text-ink-950 dark:text-white">
              Community Reviews ({reviews.length})
            </h2>

            {reviews.length === 0 ? (
              <div className="rounded-2xl border border-ink-950/10 dark:border-white/10 bg-white dark:bg-ink-900 p-10 text-center text-sm text-ink-500 dark:text-zinc-400">
                No reviews yet. Be the first critic in the vault.
              </div>
            ) : (
              reviews.map((r) => {
                const isMine = user && user.userId === r.userId;
                const isEditing = editingId === r.reviewId;

                return (
                  <div
                    key={r.reviewId}
                    className="rounded-2xl border border-ink-950/10 dark:border-white/10 bg-white dark:bg-ink-900 p-5 space-y-3"
                  >
                    <div className="flex items-center justify-between gap-3">
                      <div className="flex items-center gap-3">
                        <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-vermilion-500/15 text-sm font-bold text-vermilion-500">
                          {r.username[0].toUpperCase()}
                        </div>
                        <div>
                          <p className="text-sm font-bold text-ink-950 dark:text-white">
                            {r.username}
                          </p>
                          <p className="text-[11px] text-ink-500 dark:text-zinc-500">{r.reviewDate}</p>
                        </div>
                      </div>

                      <div className="flex items-center gap-2">
                        <span className="inline-flex items-center gap-1 rounded-lg bg-paper-100 dark:bg-ink-800 px-2.5 py-1 text-xs font-bold text-ink-950 dark:text-white">
                          <Star className="h-3.5 w-3.5 fill-vermilion-500 text-vermilion-500" />
                          {r.rating.toFixed(1)}
                        </span>
                        {isMine && !isEditing && (
                          <>
                            <button
                              onClick={() => startEdit(r)}
                              title="Edit review"
                              className="rounded-lg border border-ink-950/10 dark:border-white/10 p-1.5 text-ink-500 hover:border-vermilion-500 hover:text-vermilion-500"
                            >
                              <Edit3 className="h-3.5 w-3.5" />
                            </button>
                            <button
                              disabled={deletingId === r.reviewId}
                              onClick={() => handleDeleteReview(r.reviewId)}
                              title="Delete review"
                              className="rounded-lg border border-ink-950/10 dark:border-white/10 p-1.5 text-ink-500 hover:border-vermilion-500 hover:text-vermilion-500 disabled:opacity-50"
                            >
                              <Trash2 className="h-3.5 w-3.5" />
                            </button>
                          </>
                        )}
                      </div>
                    </div>

                    {isEditing ? (
                      <div className="space-y-3 pt-2">
                        <div className="flex items-center gap-3">
                          <input
                            type="range"
                            min="1.0"
                            max="10.0"
                            step="0.1"
                            value={editRating}
                            onChange={(e) => setEditRating(e.target.value)}
                            className="flex-1 accent-vermilion-500"
                          />
                          <span className="text-xs font-bold text-vermilion-500 tabular-nums">
                            {Number(editRating).toFixed(1)}
                          </span>
                        </div>
                        <textarea
                          rows={3}
                          value={editComment}
                          onChange={(e) => setEditComment(e.target.value)}
                          className="w-full rounded-xl border border-ink-950/15 dark:border-white/15 bg-paper-50 dark:bg-ink-950 p-3 text-sm text-ink-950 dark:text-white"
                        />
                        {editError && (
                          <p className="text-xs font-medium text-vermilion-500">{editError}</p>
                        )}
                        <div className="flex gap-2 justify-end">
                          <button
                            onClick={() => setEditingId(null)}
                            className="rounded-full border border-ink-950/15 dark:border-white/15 px-4 py-1.5 text-xs font-semibold"
                          >
                            Cancel
                          </button>
                          <button
                            disabled={savingEdit}
                            onClick={() => handleSaveEdit(r.reviewId)}
                            className="rounded-full bg-vermilion-500 px-4 py-1.5 text-xs font-bold text-white disabled:opacity-50"
                          >
                            {savingEdit ? "Saving..." : "Save Changes"}
                          </button>
                        </div>
                      </div>
                    ) : (
                      <p className="text-sm leading-relaxed text-ink-700 dark:text-zinc-300">
                        {r.comment}
                      </p>
                    )}
                  </div>
                );
              })
            )}
          </div>
        </div>
      </section>

      {modalTarget && (
        <FilmographyModal
          person={modalTarget.person}
          role={modalTarget.role}
          onClose={() => setModalTarget(null)}
        />
      )}
    </div>
  );
}
