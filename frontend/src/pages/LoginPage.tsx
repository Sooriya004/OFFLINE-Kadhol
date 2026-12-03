import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowLeft, Sparkles } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { ApiError } from "../lib/api";
import { Button, Card } from "../components/ui";

const DEMO_ACCOUNTS = [
  {
    name: "Aarav Krishnan",
    email: "aarav@offline.in",
    detail: "25 • Velachery • 2 of 3 slots, 2 incoming notes, 1 ready match",
  },
  {
    name: "Meera Sundaram",
    email: "meera@offline.in",
    detail: "24 • Anna Nagar • Proposed Saturday date itinerary with Aarav",
  },
  {
    name: "Ananya Iyer",
    email: "ananya@offline.in",
    detail: "26 • Besant Nagar • Cycling host & mutual close requested",
  },
  {
    name: "Diya Venkatesh",
    email: "diya@offline.in",
    detail: "24 • Adyar • Sent movie prompt note to Aarav",
  },
];

export function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const performLogin = async (targetEmail: string, targetPass: string) => {
    setError(null);
    setSubmitting(true);
    try {
      const res = await login(targetEmail, targetPass);
      navigate(res.user.onboarding_completed ? "/discover" : "/onboarding");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Invalid email or password.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    void performLogin(email, password);
  };

  return (
    <div className="min-h-screen bg-canvas flex flex-col justify-center py-10 px-4">
      <div className="max-w-lg w-full mx-auto space-y-6">
        <Link to="/" className="inline-flex items-center gap-1.5 text-[13px] font-medium text-muted-strong hover:text-ink">
          <ArrowLeft className="w-4 h-4" />
          Back to OFFLINE
        </Link>

        <Card className="p-6 sm:p-8">
          <h1 className="font-serif text-3xl text-ink">Welcome back</h1>
          <p className="text-[15px] text-muted-strong mt-1">Sign in to continue your conversations and plans.</p>

          {error && (
            <div className="mt-4 text-[13px] text-error bg-error/10 border border-error/25 rounded-control p-3">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            <div>
              <label className="block text-[13px] font-medium text-ink mb-1.5">Email</label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="aarav@offline.in"
                className="w-full rounded-control border border-border bg-canvas px-3.5 py-2.5 text-sm text-ink"
              />
            </div>

            <div>
              <label className="block text-[13px] font-medium text-ink mb-1.5">Password</label>
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className="w-full rounded-control border border-border bg-canvas px-3.5 py-2.5 text-sm text-ink"
              />
            </div>

            <Button type="submit" disabled={submitting} className="w-full" size="lg">
              {submitting ? "Signing in..." : "Sign in"}
            </Button>
          </form>

          <p className="text-[13px] text-center text-muted-strong mt-6">
            New to OFFLINE?{" "}
            <Link to="/register" className="text-terracotta font-medium hover:underline underline-offset-4">
              Create an account
            </Link>
          </p>
        </Card>

        {/* Evaluator Quick Sign-In Panel */}
        <Card className="p-5 bg-surface/80">
          <div className="flex flex-wrap items-center justify-between gap-2 mb-3.5">
            <span className="text-[13px] font-medium text-terracotta inline-flex items-center gap-1.5">
              <Sparkles className="w-4 h-4" />
              Evaluator demo accounts
            </span>
            <code className="text-xs bg-canvas px-2.5 py-1 rounded-control border border-border text-ink">
              Pass: OfflineDemo2026!
            </code>
          </div>
          <div className="grid sm:grid-cols-2 gap-2.5">
            {DEMO_ACCOUNTS.map((acc) => (
              <button
                key={acc.email}
                type="button"
                disabled={submitting}
                onClick={() => void performLogin(acc.email, "OfflineDemo2026!")}
                className="text-left rounded-control bg-canvas hover:bg-peach/45 border border-border p-3.5 transition-colors duration-150"
              >
                <div className="text-sm font-medium text-ink">{acc.name}</div>
                <div className="text-xs text-terracotta font-medium">{acc.email}</div>
                <div className="text-xs text-muted-strong mt-1 leading-snug">{acc.detail}</div>
              </button>
            ))}
          </div>
        </Card>
      </div>
    </div>
  );
}
