import { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import { api } from "../services/api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try {
      const raw = localStorage.getItem("framevault_auth");
      const parsed = raw ? JSON.parse(raw) : null;
      return parsed?.token && parsed?.userId ? parsed : null;
    } catch {
      return null;
    }
  });
  const [watchlist, setWatchlist] = useState([]);
  const [watchlistIds, setWatchlistIds] = useState(new Set());
  const [pendingWatchlistIds, setPendingWatchlistIds] = useState(new Set());
  const pendingRef = useRef(new Set());

  const logout = useCallback(() => {
    localStorage.removeItem("framevault_auth");
    setUser(null);
    setWatchlist([]);
    setWatchlistIds(new Set());
  }, []);

  useEffect(() => {
    const onUnauthorized = () => logout();
    window.addEventListener("framevault:unauthorized", onUnauthorized);
    return () => window.removeEventListener("framevault:unauthorized", onUnauthorized);
  }, [logout]);

  useEffect(() => {
    if (!user?.token) return;
    let active = true;
    api.me().catch(() => {
      if (active) logout();
    });
    return () => {
      active = false;
    };
  }, [user?.token, logout]);

  const refreshWatchlist = useCallback(async (activeUser) => {
    const target = activeUser ?? user;
    if (!target?.userId || !target?.token) {
      setWatchlist([]);
      setWatchlistIds(new Set());
      return;
    }
    try {
      const items = await api.getWatchlist(target.userId);
      setWatchlist(items);
      setWatchlistIds(new Set(items.map((m) => m.movieId)));
    } catch {
      setWatchlist([]);
      setWatchlistIds(new Set());
    }
  }, [user]);

  useEffect(() => {
    refreshWatchlist(user);
  }, [user, refreshWatchlist]);

  const setSession = (userObj) => {
    localStorage.setItem("framevault_auth", JSON.stringify(userObj));
    setUser(userObj);
  };

  const toggleWatchlist = async (movieId) => {
    if (!user?.userId || pendingRef.current.has(movieId)) return false;
    pendingRef.current.add(movieId);
    setPendingWatchlistIds(new Set(pendingRef.current));
    try {
      const isSaved = watchlistIds.has(movieId);
      const action = isSaved ? "remove" : "add";
      await api.modifyWatchlist(user.userId, movieId, action);
      await refreshWatchlist(user);
      return !isSaved;
    } finally {
      pendingRef.current.delete(movieId);
      setPendingWatchlistIds(new Set(pendingRef.current));
    }
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        watchlist,
        watchlistIds,
        pendingWatchlistIds,
        setSession,
        logout,
        toggleWatchlist,
        refreshWatchlist,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
