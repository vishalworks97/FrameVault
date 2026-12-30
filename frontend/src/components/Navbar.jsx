import { Bookmark, Film, LogOut, Menu, Moon, Sun, User, Users, X } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, NavLink, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { api } from "../services/api";
import { useTheme } from "../context/ThemeContext";

export default function Navbar() {
  const { user, watchlistIds, logout } = useAuth();
  const { dark, toggleTheme } = useTheme();
  const [mobileOpen, setMobileOpen] = useState(false);
  const navigate = useNavigate();
  const [adminToken, setAdminToken] = useState(null);
  useEffect(() => {
    let active = true;
    if (user?.token) api.adminAccess().then(() => { if (active) setAdminToken(user.token); }).catch(() => { if (active) setAdminToken(null); });
    return () => { active = false; };
  }, [user?.token]);
  const isAdmin = !!user?.token && adminToken === user.token;

  const navLinkClass = ({ isActive }) =>
    `inline-flex items-center gap-1.5 whitespace-nowrap rounded-full px-3.5 py-1.5 text-xs font-semibold tracking-wide transition-all ${
      isActive
        ? "bg-ink-950 text-paper-50 dark:bg-vermilion-500 dark:text-white"
        : "text-ink-500 hover:text-ink-950 dark:text-zinc-300 dark:hover:text-white"
    }`;

  const handleLogout = () => {
    logout();
    setMobileOpen(false);
    navigate("/");
  };

  return (
    <header className="sticky top-0 z-50 border-b border-ink-950/10 dark:border-white/10 bg-paper-50/90 dark:bg-ink-950/90 backdrop-blur-xl">
      <div className="mx-auto flex max-w-7xl items-center justify-between gap-4 px-4 py-3 sm:px-6 lg:px-8">
        {/* Brand */}
        <Link to="/" className="group flex shrink-0 items-center gap-2.5 whitespace-nowrap">
          <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-vermilion-500 text-white shadow-sm group-hover:bg-vermilion-600 transition">
            <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="2.2">
              <rect x="3" y="4" width="18" height="16" rx="2" />
              <path d="M7 4v16M17 4v16M3 9h4M3 15h4M17 9h4M17 15h4" />
            </svg>
          </span>
          <div className="flex items-baseline gap-1">
            <span className="font-display text-lg font-bold tracking-tight text-ink-950 dark:text-white">
              Frame
            </span>
            <span className="font-serif text-xl italic text-vermilion-500">Vault</span>
          </div>
        </Link>

        {/* Center Segmented Nav */}
        <nav className="hidden lg:flex items-center gap-1 rounded-full border border-ink-950/10 dark:border-white/10 bg-paper-100/80 dark:bg-ink-900 p-1">
          <NavLink to="/" end className={navLinkClass}>
            <Film className="h-3.5 w-3.5" />
            Archive
          </NavLink>
          {isAdmin && <NavLink to="/admin" className={navLinkClass}>Admin</NavLink>}
          <NavLink to="/actors" className={navLinkClass}>
            <Users className="h-3.5 w-3.5" />
            Talent
          </NavLink>
          <NavLink to="/watchlist" className={navLinkClass}>
            <Bookmark className="h-3.5 w-3.5" />
            My Vault
            {user && watchlistIds.size > 0 && (
              <span className="ml-0.5 rounded-full bg-vermilion-500 px-1.5 py-0.2 text-[10px] font-bold text-white">
                {watchlistIds.size}
              </span>
            )}
          </NavLink>
        </nav>

        {/* Right Controls */}
        <div className="hidden lg:flex shrink-0 items-center gap-2.5 whitespace-nowrap">
          <button
            type="button"
            onClick={toggleTheme}
            aria-label="Toggle color theme"
            title={dark ? "Switch to Archival Paper (Light)" : "Switch to Theater Mode (Dark)"}
            className="flex h-9 w-9 items-center justify-center rounded-full border border-ink-950/10 dark:border-white/10 bg-white dark:bg-ink-900 text-ink-700 dark:text-zinc-300 hover:border-vermilion-500 hover:text-vermilion-500 transition"
          >
            {dark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </button>

          {user ? (
            <>
              <div className="flex items-center gap-2 rounded-full border border-ink-950/10 dark:border-white/10 bg-white dark:bg-ink-900 px-3.5 py-1.5 text-xs font-semibold">
                <User className="h-3.5 w-3.5 text-vermilion-500" />
                <span className="text-ink-950 dark:text-white">{user.username}</span>
              </div>
              <button
                onClick={handleLogout}
                className="inline-flex items-center gap-1.5 rounded-full border border-ink-950/10 dark:border-white/10 bg-white dark:bg-ink-900 px-3.5 py-1.5 text-xs font-semibold text-ink-700 dark:text-zinc-300 hover:border-vermilion-500 hover:text-vermilion-500 transition"
              >
                <LogOut className="h-3.5 w-3.5" />
                Sign Out
              </button>
            </>
          ) : (
            <>
              <Link
                to="/login"
                className="rounded-full border border-ink-950/15 dark:border-white/15 px-4 py-1.5 text-xs font-semibold text-ink-900 dark:text-zinc-200 hover:border-ink-950 dark:hover:border-white transition"
              >
                Sign In
              </Link>
              <Link
                to="/signup"
                className="rounded-full bg-vermilion-500 px-4 py-1.5 text-xs font-bold text-white hover:bg-vermilion-600 transition"
              >
                Join Vault
              </Link>
            </>
          )}
        </div>

        {/* Mobile Controls */}
        <div className="flex lg:hidden items-center gap-2">
          <button
            type="button"
            onClick={toggleTheme}
            aria-label="Toggle color theme"
            className="flex h-9 w-9 items-center justify-center rounded-full border border-ink-950/10 dark:border-white/10 bg-white dark:bg-ink-900 text-ink-700 dark:text-zinc-300"
          >
            {dark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </button>
          <button
            onClick={() => setMobileOpen(!mobileOpen)}
            className="rounded-lg border border-ink-950/10 dark:border-white/10 p-2 text-ink-800 dark:text-zinc-200"
            aria-label="Toggle Menu"
          >
            {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>
      </div>

      {mobileOpen && (
        <div className="lg:hidden border-t border-ink-950/10 dark:border-white/10 bg-paper-50 dark:bg-ink-900 px-4 py-4 space-y-3">
          <div className="flex flex-wrap gap-2">
            <NavLink to="/" end onClick={() => setMobileOpen(false)} className={navLinkClass}>
              <Film className="h-3.5 w-3.5" /> Archive
            </NavLink>
            {isAdmin && <NavLink to="/admin" onClick={() => setMobileOpen(false)} className={navLinkClass}>Admin</NavLink>}
            <NavLink to="/actors" onClick={() => setMobileOpen(false)} className={navLinkClass}>
              <Users className="h-3.5 w-3.5" /> Talent
            </NavLink>
            <NavLink to="/watchlist" onClick={() => setMobileOpen(false)} className={navLinkClass}>
              <Bookmark className="h-3.5 w-3.5" /> My Vault
            </NavLink>
          </div>
          <div className="pt-3 border-t border-ink-950/10 dark:border-white/10 flex items-center gap-3">
            {user ? (
              <>
                <span className="text-sm font-semibold text-vermilion-500">{user.username}</span>
                <button
                  onClick={handleLogout}
                  className="ml-auto rounded-full border border-ink-950/15 dark:border-white/15 px-4 py-1.5 text-xs font-semibold"
                >
                  Sign Out
                </button>
              </>
            ) : (
              <>
                <Link
                  to="/login"
                  onClick={() => setMobileOpen(false)}
                  className="rounded-full border border-ink-950/15 dark:border-white/15 px-4 py-1.5 text-xs font-semibold"
                >
                  Sign In
                </Link>
                <Link
                  to="/signup"
                  onClick={() => setMobileOpen(false)}
                  className="rounded-full bg-vermilion-500 px-4 py-1.5 text-xs font-bold text-white"
                >
                  Join Vault
                </Link>
              </>
            )}
          </div>
        </div>
      )}
    </header>
  );
}
