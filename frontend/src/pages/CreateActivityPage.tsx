import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useQueryClient } from "@tanstack/react-query";
import { ArrowLeft } from "lucide-react";
import { AppShell } from "../components/AppShell";
import { Button, Card } from "../components/ui";
import { ACTIVITY_TYPE_LABELS, api, ApiError } from "../lib/api";
import type { ActivityPostOut } from "../types/api";

export function CreateActivityPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const defaultDate = new Date(Date.now() + 3 * 24 * 60 * 60 * 1000).toISOString().slice(0, 16);

  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [activityType, setActivityType] = useState("badminton");
  const [location, setLocation] = useState("");
  const [eventTime, setEventTime] = useState(defaultDate);
  const [formatPref, setFormatPref] = useState<"group" | "one_to_one">("group");
  const [maxParticipants, setMaxParticipants] = useState(4);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSaving(true);
    try {
      const created = await api.post<ActivityPostOut>("/friends/activities", {
        title,
        description,
        activity_type: activityType,
        location,
        event_time: new Date(eventTime).toISOString(),
        format_preference: formatPref,
        max_participants: formatPref === "one_to_one" ? 2 : maxParticipants,
        visibility: "public",
      });
      queryClient.invalidateQueries({ queryKey: ["friends", "activities"] });
      navigate(`/friends/${created.id}`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not create activity post.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <AppShell>
      <div className="max-w-xl mx-auto space-y-5">
        <Link to="/friends" className="inline-flex items-center gap-1.5 text-[13px] font-medium text-muted-strong hover:text-ink">
          <ArrowLeft className="w-4 h-4" />
          Back to activity board
        </Link>

        <Card className="p-6 sm:p-8">
          <p className="text-[13px] font-medium text-sage">Host Locally</p>
          <h1 className="font-serif text-3xl text-ink mt-1">Post a community activity</h1>
          <p className="text-[15px] text-muted-strong mt-1.5 leading-relaxed">
            Invite people for sports, walks, concerts, or hobbies — friendship-first and open to requests.
          </p>

          {error && (
            <div className="mt-4 text-[13px] text-error bg-error/10 border border-error/25 rounded-control p-3">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            <div>
              <label className="block text-[13px] font-medium text-ink mb-1.5">Title</label>
              <input
                type="text"
                required
                minLength={5}
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="e.g. Sunday morning badminton in Velachery"
                className="w-full rounded-control border border-border bg-canvas px-3.5 py-2.5 text-sm text-ink"
              />
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-[13px] font-medium text-ink mb-1.5">Activity category</label>
                <select
                  value={activityType}
                  onChange={(e) => setActivityType(e.target.value)}
                  className="w-full rounded-control border border-border bg-canvas px-3 py-2.5 text-sm text-ink"
                >
                  {Object.entries(ACTIVITY_TYPE_LABELS).map(([k, v]) => (
                    <option key={k} value={k}>
                      {v}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-[13px] font-medium text-ink mb-1.5">Location</label>
                <input
                  type="text"
                  required
                  value={location}
                  onChange={(e) => setLocation(e.target.value)}
                  placeholder="Neighborhood or city (e.g. Bandra, Mumbai)"
                  className="w-full rounded-control border border-border bg-canvas px-3.5 py-2.5 text-sm text-ink"
                />
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-[13px] font-medium text-ink mb-1.5">Date & time</label>
                <input
                  type="datetime-local"
                  required
                  value={eventTime}
                  onChange={(e) => setEventTime(e.target.value)}
                  className="w-full rounded-control border border-border bg-canvas px-3 py-2.5 text-sm text-ink"
                />
              </div>
              <div>
                <label className="block text-[13px] font-medium text-ink mb-1.5">Format</label>
                <select
                  value={formatPref}
                  onChange={(e) => setFormatPref(e.target.value as "group" | "one_to_one")}
                  className="w-full rounded-control border border-border bg-canvas px-3 py-2.5 text-sm text-ink"
                >
                  <option value="group">Group meetup</option>
                  <option value="one_to_one">1-on-1 buddy</option>
                </select>
              </div>
            </div>

            {formatPref === "group" && (
              <div>
                <label className="block text-[13px] font-medium text-ink mb-1.5">
                  Max participants (including you)
                </label>
                <input
                  type="number"
                  min={2}
                  max={30}
                  value={maxParticipants}
                  onChange={(e) => setMaxParticipants(Number(e.target.value))}
                  className="w-full rounded-control border border-border bg-canvas px-3.5 py-2.5 text-sm text-ink"
                />
              </div>
            )}

            <div>
              <label className="block text-[13px] font-medium text-ink mb-1.5">Description</label>
              <textarea
                rows={4}
                required
                minLength={10}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Share skill level, meeting point, and vibe..."
                className="w-full rounded-control border border-border bg-canvas px-3.5 py-2.5 text-sm text-ink"
              />
            </div>

            <Button type="submit" variant="sage" disabled={saving} className="w-full" size="lg">
              {saving ? "Publishing..." : "Publish Activity"}
            </Button>
          </form>
        </Card>
      </div>
    </AppShell>
  );
}
