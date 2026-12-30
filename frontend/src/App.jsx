import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import Navbar from "./components/Navbar";
import { AuthProvider } from "./context/AuthContext";
import { ThemeProvider } from "./context/ThemeContext";
import AdminPage from "./pages/AdminPage";
import AuthPage from "./pages/AuthPage";
import BrowsePage from "./pages/BrowsePage";
import DirectoryPage from "./pages/DirectoryPage";
import MovieDetailsPage from "./pages/MovieDetailsPage";
import WatchlistPage from "./pages/WatchlistPage";

export default function App() {
  return (
    <ThemeProvider>
      <AuthProvider>
        <BrowserRouter>
          <div className="min-h-screen flex flex-col bg-paper-100 text-ink-950 dark:bg-ink-950 dark:text-paper-50 transition-colors duration-200">
            <Navbar />
            <main className="flex-1">
              <Routes>
                <Route path="/" element={<BrowsePage />} />
                <Route path="/movies/:id" element={<MovieDetailsPage />} />
                <Route path="/actors" element={<DirectoryPage />} />
                <Route path="/watchlist" element={<WatchlistPage />} />
                <Route path="/admin" element={<AdminPage />} />
                <Route path="/login" element={<AuthPage mode="login" />} />
                <Route path="/signup" element={<AuthPage mode="signup" />} />
                <Route path="*" element={<Navigate to="/" replace />} />
              </Routes>
            </main>
            <footer className="border-t border-ink-950/10 dark:border-white/10 bg-paper-50 dark:bg-ink-950 py-6 text-center text-xs text-ink-500 dark:text-zinc-500">
              FrameVault · Curated Film Archive &amp; Reviews · Built with Python FastAPI, SQLite &amp; React
            </footer>
          </div>
        </BrowserRouter>
      </AuthProvider>
    </ThemeProvider>
  );
}
