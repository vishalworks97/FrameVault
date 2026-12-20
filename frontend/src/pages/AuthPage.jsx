import { Eye, EyeOff, Film, Sparkles } from "lucide-react";
import { useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { api } from "../services/api";

export default function AuthPage({ mode = "login" }) {
  const isSignup = mode === "signup";
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [showPw, setShowPw] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const { user, setSession } = useAuth();
  const navigate = useNavigate();

  if (user) {
    return <Navigate to="/" replace />;
  }

  const handleSubmit = async (e) => {
    e.preventDefault();
    const cleanUser = username.trim();
    if (!cleanUser) {
      setError("Username cannot be empty.");
      return;
    }
    if (isSignup && (!password.trim() || password.length < 6)) {
      setError("Password must be at least 6 non-whitespace characters.");
      return;
    }
    setError("");
    setLoading(true);
    try {
      const userObj = isSignup
        ? await api.signup(cleanUser, password)
        : await api.login(cleanUser, password);
      setSession(userObj);
      navigate("/");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const fillDemoAccount = () => {
    setUsername("noir_critic");
    setPassword("cinema123");
  };

  return (
    <div className="mx-auto flex min-h-[calc(100vh-72px)] max-w-4xl items-center px-4 py-12 sm:px-6 lg:px-8">
      <div className="grid w-full grid-cols-1 overflow-hidden rounded-3xl border border-ink-950/10 dark:border-white/10 bg-white dark:bg-ink-900 shadow-editorial dark:shadow-editorialDark md:grid-cols-12">
        {/* Left Editorial Panel */}
        <div className="flex flex-col justify-between bg-ink-950 p-8 text-white md:col-span-5">
          <div>
            <div className="inline-flex items-center gap-2 rounded-full bg-vermilion-500 px-3 py-1 text-[11px] font-bold uppercase tracking-widest text-white">
              <Film className="h-3.5 w-3.5" />
              FrameVault
            </div>
            <h1 className="mt-5 font-display text-3xl font-bold leading-tight">
              {isSignup ? "Join the Film Archive" : "Welcome Back to FrameVault"}
            </h1>
            <p className="mt-3 text-sm leading-relaxed text-zinc-400">
              {isSignup
                ? "Create your FrameVault account to rate films, publish critiques, and curate your personal watchlist."
                : "Sign in to manage your personal vault, edit critiques, and explore cast filmographies."}
            </p>
          </div>

          {!isSignup && (
            <div className="mt-8 rounded-2xl border border-white/10 bg-ink-900 p-4">
              <div className="flex items-center gap-2 text-xs font-bold text-vermilion-400">
                <Sparkles className="h-3.5 w-3.5" /> Demo Account Available
              </div>
              <p className="mt-1 text-xs text-zinc-400">
                User: <code className="text-white">noir_critic</code> · Pass:{" "}
                <code className="text-white">cinema123</code>
              </p>
              <button
                type="button"
                onClick={fillDemoAccount}
                className="mt-3 rounded-full border border-vermilion-400/50 px-3.5 py-1 text-xs font-semibold text-vermilion-400 hover:bg-vermilion-500 hover:text-white transition"
              >
                Use Demo Credentials
              </button>
            </div>
          )}
        </div>

        {/* Right Form */}
        <div className="p-8 sm:p-10 md:col-span-7 flex flex-col justify-center">
          <h2 className="font-display text-2xl font-bold text-ink-950 dark:text-white">
            {isSignup ? "Create Account" : "Sign In"}
          </h2>
          <p className="mt-1 text-xs text-ink-500 dark:text-zinc-400">
            {isSignup ? "Already a member?" : "New to FrameVault?"}{" "}
            <Link
              to={isSignup ? "/login" : "/signup"}
              className="font-bold text-vermilion-500 hover:underline"
            >
              {isSignup ? "Sign in here" : "Create an account"}
            </Link>
          </p>

          <form onSubmit={handleSubmit} className="mt-6 space-y-5">
            <div>
              <label
                htmlFor="usernameInput"
                className="block text-xs font-bold uppercase tracking-wider text-ink-700 dark:text-zinc-300 mb-2"
              >
                Username
              </label>
              <input
                id="usernameInput"
                type="text"
                required
                minLength={3}
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="e.g. noir_critic"
                className="w-full rounded-xl border border-ink-950/15 dark:border-white/15 bg-paper-50 dark:bg-ink-950 px-4 py-3 text-sm text-ink-950 dark:text-white placeholder-ink-500 dark:placeholder-zinc-500 focus:border-vermilion-500 focus:outline-none"
              />
            </div>

            <div>
              <label
                htmlFor="passwordInput"
                className="block text-xs font-bold uppercase tracking-wider text-ink-700 dark:text-zinc-300 mb-2"
              >
                Password
              </label>
              <div className="relative">
                <input
                  id="passwordInput"
                  type={showPw ? "text" : "password"}
                  required
                  minLength={isSignup ? 6 : 1}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder={isSignup ? "Minimum 6 characters" : "Enter your password"}
                  className="w-full rounded-xl border border-ink-950/15 dark:border-white/15 bg-paper-50 dark:bg-ink-950 px-4 py-3 pr-11 text-sm text-ink-950 dark:text-white placeholder-ink-500 dark:placeholder-zinc-500 focus:border-vermilion-500 focus:outline-none"
                />
                <button
                  type="button"
                  onClick={() => setShowPw(!showPw)}
                  aria-label="Toggle password visibility"
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-ink-500 hover:text-ink-950 dark:hover:text-white"
                >
                  {showPw ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </button>
              </div>
            </div>

            {error && (
              <div className="rounded-xl border border-vermilion-500/40 bg-vermilion-500/10 px-4 py-2.5 text-xs font-medium text-vermilion-600 dark:text-vermilion-400">
                {error}
              </div>
            )}

            <button
              type="submit"
              disabled={loading}
              className="w-full rounded-full bg-vermilion-500 py-3 text-sm font-bold text-white hover:bg-vermilion-600 transition disabled:opacity-50"
            >
              {loading
                ? isSignup
                  ? "Creating Account..."
                  : "Signing In..."
                : isSignup
                  ? "Create Account"
                  : "Sign In"}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
