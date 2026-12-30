import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { api } from "../services/api";

const empty = { title: "", releaseYear: "", runtime: "", description: "", posterUrl: "", contentRating: "", genreIds: [], actorIds: [], directorIds: [] };
const fieldClass = "w-full rounded border border-gray-400 bg-transparent p-2";

export default function AdminPage() {
  const { user, refreshWatchlist } = useAuth();
  const [access, setAccess] = useState(null);
  const [movies, setMovies] = useState([]);
  const [choices, setChoices] = useState({ genres: [], actors: [], directors: [] });
  const [form, setForm] = useState(empty);
  const [search, setSearch] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const token = user?.token;
  useEffect(() => {
    let active = true;
    if (!token) return;
    async function load() {
      try {
        await api.adminAccess();
        if (!active) return;
        setAccess({ token, allowed: true });
        const [movies, genres, actors, directors] = await Promise.all([api.getMovies(), api.getGenres(), api.getActors(), api.getDirectors()]);
        if (active) { setMovies(movies); setChoices({ genres, actors, directors }); }
      } catch (e) {
        if (active) { setError(e.message); setAccess({ token, allowed: false }); }
      }
    }
    load();
    return () => { active = false; };
  }, [token]);
  const change = (key, value) => setForm(old => ({ ...old, [key]: value }));
  async function add(e) {
    e.preventDefault(); setBusy(true); setError(""); setMessage("");
    try {
      const movie = await api.addMovie({ ...form, releaseYear: Number(form.releaseYear), runtime: form.runtime ? Number(form.runtime) : null });
      setMovies(old => [...old, movie].sort((a,b) => a.title.localeCompare(b.title)));
      setForm(empty); setMessage("Movie added successfully.");
    } catch (e) { setError(e.message); } finally { setBusy(false); }
  }
  async function remove(movie) {
    if (!window.confirm(`Delete ${movie.title}? Its reviews and watchlist entries will also be permanently deleted.`)) return;
    setBusy(true); setError(""); setMessage("");
    try {
      await api.deleteMovie(movie.movieId);
      setMovies(old => old.filter(m => m.movieId !== movie.movieId));
      setMessage("Movie deleted successfully.");
      await refreshWatchlist(user);
    } catch (e) { setError(e.message); } finally { setBusy(false); }
  }
  if (!token) return <p className="p-8">Please <Link to="/login" className="underline">sign in</Link> as an administrator.</p>;
  if (access?.token !== token) return <p className="p-8">Checking administrator access...</p>;
  if (!access.allowed) return <p className="p-8">{error || "Administrator access required."}</p>;
  return <section className="mx-auto max-w-5xl space-y-6 p-6">
    <h1 className="text-3xl font-bold">Manage Movies</h1>
    {error && <p role="alert" className="text-red-600">{error}</p>}
    {message && <p role="status">{message}</p>}
    <form onSubmit={add} className="space-y-4 rounded-xl border border-gray-400 p-5">
      <h2 className="text-xl font-semibold">Add Movie</h2>
      <div className="grid gap-3 sm:grid-cols-2">
        {[["title","Title","text",true,255],["releaseYear","Release year","number",true],["runtime","Runtime (minutes)","number",false],["contentRating","Content rating","text",false,20],["posterUrl","Poster URL or asset path","text",false,512]].map(([key,label,type,required,maxLength]) => <label key={key}>{label}<input className={fieldClass} type={type} required={required} maxLength={maxLength} min={key === "releaseYear" ? 1888 : key === "runtime" ? 1 : undefined} max={key === "releaseYear" ? 2100 : key === "runtime" ? 10000 : undefined} value={form[key]} onChange={e => change(key,e.target.value)} /></label>)}
      </div>
      <label className="block">Description<textarea className={fieldClass} maxLength={10000} value={form.description} onChange={e => change("description",e.target.value)} /></label>
      <div className="grid gap-3 sm:grid-cols-3">
        {[["genreIds","Genres",choices.genres,"genreId","genreName"],["actorIds","Actors",choices.actors,"actorId","fullName"],["directorIds","Directors",choices.directors,"directorId","fullName"]].map(([key,label,items,id,name]) => <label key={key}>{label}<select multiple size={5} className={fieldClass} value={form[key].map(String)} onChange={e => change(key,Array.from(e.target.selectedOptions,o => Number(o.value)))}>{items.map(item => <option key={item[id]} value={item[id]}>{item[name]}</option>)}</select></label>)}
      </div>
      <p className="text-sm">Hold Ctrl (Windows) or Command (Mac) to select multiple entries.</p>
      <button disabled={busy} className="rounded bg-vermilion-500 px-5 py-2 font-semibold text-white disabled:opacity-50">Add Movie</button>
    </form>
    <h2 className="text-xl font-semibold">Existing Movies ({movies.length})</h2>
    <input aria-label="Search movies" className={fieldClass} placeholder="Search movies..." value={search} onChange={e => setSearch(e.target.value)} />
    <div className="divide-y divide-gray-400">{movies.filter(m => m.title.toLowerCase().includes(search.toLowerCase())).map(movie => <div key={movie.movieId} className="flex items-center justify-between gap-3 py-3"><Link to={`/movies/${movie.movieId}`}>{movie.title} ({movie.releaseYear})</Link><button type="button" disabled={busy} onClick={() => remove(movie)} className="rounded bg-red-700 px-3 py-2 text-white disabled:opacity-50">Remove</button></div>)}</div>
  </section>;
}
