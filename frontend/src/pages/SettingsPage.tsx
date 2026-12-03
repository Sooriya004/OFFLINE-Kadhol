import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useMutation } from "@tanstack/react-query";
import { AlertTriangle, MapPin, ShieldCheck, Trash2 } from "lucide-react";
import { AppShell } from "../components/AppShell";
import { Button, Card, SectionHeader } from "../components/ui";
import { api, ApiError } from "../lib/api";
import { useAuth } from "../context/AuthContext";

export function SettingsPage() {
  const { profile, user, refreshSession, logout } = useAuth();
  const navigate = useNavigate();

  const [confirmDelete, setConfirmDelete] = useState("");
  const [deleteError, setDeleteError] = useState<string | null>(null);
  const [savedNotice, setSavedNotice] = useState<string | null>(null);

  const consentMut = useMutation({
    mutationFn: (consent: boolean) =>
      api.patch("/profiles/me/location-consent", { location_sharing_consent: consent }),
    onSuccess: async () => {
      await refreshSession();
      setSavedNotice("Location sharing preference updated.");
    },
  });

  const deleteMut = useMutation({
    mutationFn: () => api.del("/auth/account", { confirm_text: confirmDelete }),
    onSuccess: () => {
      logout();
      navigate("/");
    },
    onError: (err) => setDeleteError(err instanceof ApiError ? err.message : "Could not delete account."),
  });

  const handleDelete = (e: React.FormEvent) => {
    e.preventDefault();
    setDeleteError(null);
    deleteMut.mutate();
  };

  return (
    <AppShell>
      <div className="max-w-2xl mx-auto space-y-6">
        <SectionHeader eyebrow="Account" eyebrowTone="muted" title="Settings & Privacy" />

        {savedNotice && (
          <div className="rounded-card bg-sage-soft border border-sage/35 p-4 text-[13px] text-success font-medium">
            {savedNotice}
          </div>
        )}

        <Card className="space-y-4">
          <div className="flex items-start gap-3">
            <MapPin className="w-5 h-5 text-terracotta shrink-0 mt-0.5" />
            <div className="flex-1">
              <h2 className="font-serif text-xl text-ink">Neighborhood Location Consent</h2>
              <p className="text-[13px] text-muted-strong mt-1 leading-relaxed">
                OFFLINE stores only quantized neighborhood coordinates (~1.1 km precision) and never tracks live
                GPS. Toggle whether matches can auto-fill your approximate neighborhood in the AI Date Planner.
              </p>
              <label className="mt-3.5 inline-flex items-center gap-2.5 text-sm font-medium text-ink cursor-pointer">
                <input
                  type="checkbox"
                  checked={Boolean(profile?.location_sharing_consent)}
                  onChange={(e) => consentMut.mutate(e.target.checked)}
                  className="rounded border-border text-terracotta"
                />
                Allow approximate neighborhood sharing with matches for date planning
              </label>
            </div>
          </div>
        </Card>

        <Card className="space-y-4">
          <h2 className="font-serif text-xl text-ink flex items-center gap-2">
            <ShieldCheck className="w-5 h-5 text-sage" />
            Safety &amp; Legal (DPDP Act 2023)
          </h2>
          <p className="text-[13px] text-muted-strong">Signed in as {user?.email} • Verified 18+ account</p>
          <div className="flex flex-wrap gap-2.5 pt-1">
            <Link to="/safety">
              <Button variant="secondary" size="sm">
                Blocked Users &amp; Reports
              </Button>
            </Link>
            <Link to="/privacy">
              <Button variant="secondary" size="sm">
                Privacy Policy
              </Button>
            </Link>
            <Link to="/terms">
              <Button variant="secondary" size="sm">
                Terms of Service
              </Button>
            </Link>
          </div>
        </Card>

        <Card className="border-error/40 space-y-4">
          <div className="flex items-start gap-3">
            <AlertTriangle className="w-5 h-5 text-error shrink-0 mt-0.5" />
            <div>
              <h2 className="font-serif text-xl text-error">Delete Account Permanently</h2>
              <p className="text-[13px] text-muted-strong mt-1 leading-relaxed">
                This permanently erases your profile, photos, matches, conversations, date plans, and activity
                posts. This action cannot be undone.
              </p>
            </div>
          </div>

          {deleteError && (
            <div className="text-[13px] text-error bg-error/10 border border-error/25 rounded-control p-3">
              {deleteError}
            </div>
          )}

          <form onSubmit={handleDelete} className="flex flex-wrap gap-2.5">
            <input
              type="text"
              value={confirmDelete}
              onChange={(e) => setConfirmDelete(e.target.value)}
              placeholder="Type DELETE to confirm"
              className="flex-1 min-w-[200px] rounded-control border border-error/40 bg-canvas px-3.5 py-2 text-sm text-ink"
            />
            <Button
              type="submit"
              variant="danger"
              disabled={deleteMut.isPending || confirmDelete.trim().toUpperCase() !== "DELETE"}
            >
              <Trash2 className="w-4 h-4" />
              {deleteMut.isPending ? "Deleting..." : "Delete Account"}
            </Button>
          </form>
        </Card>
      </div>
    </AppShell>
  );
}
