import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowLeft } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { ApiError } from "../lib/api";
import { Button, Card } from "../components/ui";

export function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [dateOfBirth, setDateOfBirth] = useState("");
  const [gender, setGender] = useState("woman");
  const [acceptedTerms, setAcceptedTerms] = useState(false);
  const [acceptedPrivacy, setAcceptedPrivacy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    if (!dateOfBirth) {
      setError("Date of birth is required to verify 18+ eligibility.");
      return;
    }
    const dobDate = new Date(dateOfBirth);
    const today = new Date();
    let age = today.getFullYear() - dobDate.getFullYear();
    const m = today.getMonth() - dobDate.getMonth();
    if (m < 0 || (m === 0 && today.getDate() < dobDate.getDate())) {
      age--;
    }
    if (age < 18) {
      setError("You must be at least 18 years old to join OFFLINE.");
      return;
    }
    if (!acceptedTerms || !acceptedPrivacy) {
      setError("Please review and consent to the Terms of Service and Privacy Policy.");
      return;
    }

    setSubmitting(true);
    try {
      await register({
        email,
        password,
        display_name: displayName,
        date_of_birth: dateOfBirth,
        gender,
        accepted_terms: acceptedTerms,
        accepted_privacy: acceptedPrivacy,
      });
      navigate("/onboarding");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Registration failed. Please check your details.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-canvas flex flex-col justify-center py-10 px-4">
      <div className="max-w-md w-full mx-auto space-y-5">
        <Link to="/" className="inline-flex items-center gap-1.5 text-[13px] font-medium text-muted-strong hover:text-ink">
          <ArrowLeft className="w-4 h-4" />
          Back to OFFLINE
        </Link>

        <Card className="p-6 sm:p-8">
          <h1 className="font-serif text-3xl text-ink">Join OFFLINE</h1>
          <p className="text-[15px] text-muted-strong mt-1">
            Built for intentional dating and real-world community everywhere. Adults 18+ only.
          </p>

          {error && (
            <div className="mt-4 text-[13px] text-error bg-error/10 border border-error/25 rounded-control p-3">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            <div>
              <label className="block text-[13px] font-medium text-ink mb-1.5">First name / Display name</label>
              <input
                type="text"
                required
                minLength={2}
                value={displayName}
                onChange={(e) => setDisplayName(e.target.value)}
                placeholder="e.g. Karthik"
                className="w-full rounded-control border border-border bg-canvas px-3.5 py-2.5 text-sm text-ink"
              />
            </div>

            <div>
              <label className="block text-[13px] font-medium text-ink mb-1.5">Email</label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com"
                className="w-full rounded-control border border-border bg-canvas px-3.5 py-2.5 text-sm text-ink"
              />
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-[13px] font-medium text-ink mb-1.5">Date of birth</label>
                <input
                  type="date"
                  required
                  value={dateOfBirth}
                  onChange={(e) => setDateOfBirth(e.target.value)}
                  className="w-full rounded-control border border-border bg-canvas px-3 py-2.5 text-sm text-ink"
                />
              </div>

              <div>
                <label className="block text-[13px] font-medium text-ink mb-1.5">Gender</label>
                <select
                  value={gender}
                  onChange={(e) => setGender(e.target.value)}
                  className="w-full rounded-control border border-border bg-canvas px-3 py-2.5 text-sm text-ink"
                >
                  <option value="woman">Woman</option>
                  <option value="man">Man</option>
                  <option value="non_binary">Non-binary</option>
                </select>
              </div>
            </div>

            <div>
              <label className="block text-[13px] font-medium text-ink mb-1.5">Password (min 8 chars)</label>
              <input
                type="password"
                required
                minLength={8}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className="w-full rounded-control border border-border bg-canvas px-3.5 py-2.5 text-sm text-ink"
              />
            </div>

            <div className="space-y-2.5 pt-1">
              <label className="flex items-start gap-2.5 text-[13px] text-ink cursor-pointer">
                <input
                  type="checkbox"
                  checked={acceptedTerms}
                  onChange={(e) => setAcceptedTerms(e.target.checked)}
                  className="mt-0.5 rounded border-border text-terracotta"
                />
                <span>
                  I confirm I am 18+ years old and agree to the{" "}
                  <Link to="/terms" className="underline text-terracotta">
                    Terms of Service
                  </Link>
                  .
                </span>
              </label>
              <label className="flex items-start gap-2.5 text-[13px] text-ink cursor-pointer">
                <input
                  type="checkbox"
                  checked={acceptedPrivacy}
                  onChange={(e) => setAcceptedPrivacy(e.target.checked)}
                  className="mt-0.5 rounded border-border text-terracotta"
                />
                <span>
                  I consent to the{" "}
                  <Link to="/privacy" className="underline text-terracotta">
                    Privacy Policy
                  </Link>{" "}
                  (DPDP Act 2023 aligned — neighborhood-level location only).
                </span>
              </label>
            </div>

            <Button type="submit" disabled={submitting} className="w-full" size="lg">
              {submitting ? "Creating account..." : "Create Account & Continue"}
            </Button>
          </form>

          <p className="text-[13px] text-center text-muted-strong mt-6">
            Already have an account?{" "}
            <Link to="/login" className="text-terracotta font-medium hover:underline underline-offset-4">
              Sign in
            </Link>
          </p>
        </Card>
      </div>
    </div>
  );
}
