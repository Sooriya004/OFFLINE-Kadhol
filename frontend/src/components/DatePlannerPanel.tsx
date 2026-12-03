import React, { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ArrowLeft,
  CalendarHeart,
  CheckCircle2,
  Clock,
  ExternalLink,
  IndianRupee,
  MapPin,
  Navigation,
  RefreshCw,
  Sparkles,
  ThumbsUp,
} from "lucide-react";
import { api, ApiError, resolveMediaUrl } from "../lib/api";
import { useAuth } from "../context/AuthContext";
import { Button, FilterChip, Tag } from "./ui";
import type { ConversationOut, DatePlanOut } from "../types/api";

const ACTIVITY_CHIPS = ["cafes", "books", "art", "board games", "walk", "beach", "culture"];
const FOOD_CHIPS = ["veg", "non-veg", "south indian", "continental", "coffee", "desserts"];

const FALLBACK_VENUE_IMAGES: Record<string, string> = {
  cafe: "/api/media/seed/venue_cafe_books.jpg",
  walk: "/api/media/seed/venue_botanical_walk.jpg",
  activity: "/api/media/seed/venue_boardgames_bistro.jpg",
  dinner: "/api/media/seed/venue_south_indian_dinner.jpg",
  dessert: "/api/media/seed/venue_garden_courtyard.jpg",
};

interface DatePlannerPanelProps {
  conversation: ConversationOut;
  onBackToChat: () => void;
}

export function DatePlannerPanel({ conversation, onBackToChat }: DatePlannerPanelProps) {
  const queryClient = useQueryClient();
  const { user, profile } = useAuth();

  const { data: statusInfo } = useQuery({
    queryKey: ["date-plans", "status"],
    queryFn: () =>
      api.get<{ gemini_configured: boolean; gemini_model: string; places_provider: string }>(
        "/date-plans/status"
      ),
    staleTime: 60_000,
  });

  const { data: convPlans = [], isLoading: plansLoading } = useQuery({
    queryKey: ["date-plans", conversation.id],
    queryFn: () => api.get<DatePlanOut[]>(`/conversations/${conversation.id}/date-plans`),
  });

  const [preferredDate, setPreferredDate] = useState("Saturday Evening");
  const [timeRange, setTimeRange] = useState("6:00 PM - 9:30 PM");
  const [personAArea, setPersonAArea] = useState(profile?.location || "");
  const [personBArea, setPersonBArea] = useState(
    conversation.both_location_consented && conversation.other_user.location
      ? conversation.other_user.location
      : conversation.other_user.location || ""
  );
  const [budgetInr, setBudgetInr] = useState(1000);
  const [activities, setActivities] = useState<string[]>(["cafes", "books", "walk"]);
  const [foods, setFoods] = useState<string[]>(["veg", "casual dining"]);
  const [atmosphere, setAtmosphere] = useState("casual and relaxed");
  const [travelPref, setTravelPref] = useState("metro or short auto ride");
  const [modNotes, setModNotes] = useState("");
  const [changeNote, setChangeNote] = useState("");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (profile?.location) setPersonAArea(profile.location);
    if (conversation.other_user.location) {
      setPersonBArea(conversation.other_user.location);
    }
  }, [profile?.location, conversation]);

  const generateMut = useMutation({
    mutationFn: () =>
      api.post<DatePlanOut>("/date-plans/generate", {
        conversation_id: conversation.id,
        preferred_date: preferredDate,
        time_range: timeRange,
        person_a_area: personAArea || "Central District",
        person_b_area: personBArea || personAArea || "Central District",
        budget_inr: budgetInr,
        preferred_activities: activities,
        food_preferences: foods,
        atmosphere,
        travel_preference: travelPref,
        modification_notes: modNotes.trim() || null,
      }),
    onSuccess: () => {
      setError(null);
      setModNotes("");
      queryClient.invalidateQueries({ queryKey: ["date-plans", conversation.id] });
      queryClient.invalidateQueries({ queryKey: ["messages", conversation.id] });
      queryClient.invalidateQueries({ queryKey: ["conversations"] });
    },
    onError: (err) => setError(err instanceof ApiError ? err.message : "Could not generate date plan."),
  });

  const voteMut = useMutation({
    mutationFn: ({
      planId,
      decision,
      note,
    }: {
      planId: string;
      decision: "approved" | "request_changes";
      note?: string;
    }) => api.post<DatePlanOut>(`/date-plans/${planId}/vote`, { decision, note }),
    onSuccess: () => {
      setChangeNote("");
      queryClient.invalidateQueries({ queryKey: ["date-plans", conversation.id] });
      queryClient.invalidateQueries({ queryKey: ["messages", conversation.id] });
    },
    onError: (err) => setError(err instanceof ApiError ? err.message : "Could not record vote."),
  });

  const toggleChip = (list: string[], setter: (v: string[]) => void, item: string) => {
    setter(list.includes(item) ? list.filter((x) => x !== item) : [...list, item]);
  };

  const handleGenerate = (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    generateMut.mutate();
  };

  const currentPlan = convPlans[0];
  const myVote = currentPlan?.votes.find((v) => v.user_id === user?.id);

  return (
    <div className="flex-1 overflow-y-auto bg-canvas/55 p-4 sm:p-6 space-y-6">
      {/* Top Bar inside Chat */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border pb-4">
        <div>
          <p className="text-xs font-medium text-terracotta inline-flex items-center gap-1.5">
            <Sparkles className="w-3.5 h-3.5" />
            AI Date Planner • {conversation.other_user.display_name}
            {statusInfo?.gemini_configured ? " • Live Gemini" : ""}
          </p>
          <h2 className="font-serif text-2xl text-ink mt-0.5">
            Plan a real outing together
          </h2>
        </div>

        <Button variant="secondary" size="sm" onClick={onBackToChat}>
          <ArrowLeft className="w-3.5 h-3.5" />
          Back to chat
        </Button>
      </div>

      {error && (
        <div className="rounded-control bg-error/10 border border-error/25 p-3 text-[13px] text-error">
          {error}
        </div>
      )}

      {/* Planner Controls */}
      <form
        onSubmit={handleGenerate}
        className="rounded-card bg-surface border border-border p-5 space-y-4"
      >
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-3">
          <div>
            <label className="block text-xs font-medium text-muted-strong mb-1">Day</label>
            <input
              type="text"
              required
              value={preferredDate}
              onChange={(e) => setPreferredDate(e.target.value)}
              className="w-full rounded-control border border-border bg-canvas px-3 py-2 text-[13px] text-ink"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-muted-strong mb-1">Time window</label>
            <input
              type="text"
              required
              value={timeRange}
              onChange={(e) => setTimeRange(e.target.value)}
              className="w-full rounded-control border border-border bg-canvas px-3 py-2 text-[13px] text-ink"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-muted-strong mb-1">Your neighborhood / city</label>
            <input
              type="text"
              required
              value={personAArea}
              onChange={(e) => setPersonAArea(e.target.value)}
              placeholder="e.g. Indiranagar, Bengaluru"
              className="w-full rounded-control border border-border bg-canvas px-3 py-2 text-[13px] text-ink"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-muted-strong mb-1">
              {conversation.other_user.display_name}&apos;s area
            </label>
            <input
              type="text"
              required
              value={personBArea}
              onChange={(e) => setPersonBArea(e.target.value)}
              placeholder="e.g. Koramangala, Bengaluru"
              className="w-full rounded-control border border-border bg-canvas px-3 py-2 text-[13px] text-ink"
            />
          </div>
        </div>

        <div className="grid sm:grid-cols-3 gap-4 items-center">
          <div>
            <div className="flex justify-between text-xs font-medium text-ink mb-1">
              <span>Budget (for two)</span>
              <span className="text-terracotta">₹{budgetInr}</span>
            </div>
            <input
              type="range"
              min={400}
              max={4000}
              step={100}
              value={budgetInr}
              onChange={(e) => setBudgetInr(Number(e.target.value))}
              className="w-full accent-terracotta"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-muted-strong mb-1">Atmosphere</label>
            <select
              value={atmosphere}
              onChange={(e) => setAtmosphere(e.target.value)}
              className="w-full rounded-control border border-border bg-canvas px-2.5 py-2 text-[13px] text-ink"
            >
              <option value="casual and relaxed">Casual &amp; relaxed</option>
              <option value="quiet and intimate">Quiet &amp; conversational</option>
              <option value="playful and lively">Playful &amp; lively</option>
              <option value="artsy and creative">Artsy &amp; creative</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-muted-strong mb-1">Travel preference</label>
            <select
              value={travelPref}
              onChange={(e) => setTravelPref(e.target.value)}
              className="w-full rounded-control border border-border bg-canvas px-2.5 py-2 text-[13px] text-ink"
            >
              <option value="metro or short auto ride">Metro / short auto</option>
              <option value="walkable neighborhood">Walkable cluster</option>
              <option value="equal commute split">Equal commute split</option>
            </select>
          </div>
        </div>

        <div className="flex flex-wrap gap-4">
          <div className="flex-1 min-w-[220px] space-y-1.5">
            <span className="block text-xs font-medium text-muted-strong">Activities</span>
            <div className="flex flex-wrap gap-1.5">
              {ACTIVITY_CHIPS.map((c) => (
                <FilterChip
                  key={c}
                  active={activities.includes(c)}
                  onClick={() => toggleChip(activities, setActivities, c)}
                  className="capitalize text-xs py-1 px-2.5"
                >
                  {c}
                </FilterChip>
              ))}
            </div>
          </div>
          <div className="flex-1 min-w-[220px] space-y-1.5">
            <span className="block text-xs font-medium text-muted-strong">Food</span>
            <div className="flex flex-wrap gap-1.5">
              {FOOD_CHIPS.map((c) => (
                <FilterChip
                  key={c}
                  accent="sage"
                  active={foods.includes(c)}
                  onClick={() => toggleChip(foods, setFoods, c)}
                  className="capitalize text-xs py-1 px-2.5"
                >
                  {c}
                </FilterChip>
              ))}
            </div>
          </div>
        </div>

        <div className="flex flex-wrap gap-2.5 pt-1">
          <input
            type="text"
            value={modNotes}
            onChange={(e) => setModNotes(e.target.value)}
            placeholder="Optional note for Gemini (e.g. Besant Nagar sunset walk, specialty coffee)..."
            className="flex-1 min-w-[220px] rounded-control border border-border bg-canvas px-3.5 py-2 text-[13px] text-ink"
          />
          <Button type="submit" disabled={generateMut.isPending}>
            <RefreshCw className={`w-4 h-4 ${generateMut.isPending ? "animate-spin" : ""}`} />
            {generateMut.isPending
              ? "Planning with Gemini..."
              : currentPlan
              ? "Generate Updated Plan"
              : "Generate Date Plan"}
          </Button>
        </div>
      </form>

      {/* Itinerary Local Guide Output */}
      {plansLoading ? (
        <div className="rounded-card bg-surface border border-border p-8 animate-pulse h-64" />
      ) : !currentPlan ? (
        <div className="rounded-card bg-surface border border-border p-8 text-center space-y-2">
          <CalendarHeart className="w-7 h-7 text-terracotta mx-auto" />
          <h3 className="font-serif text-xl text-ink">No itinerary generated yet</h3>
          <p className="text-[14px] text-muted-strong max-w-md mx-auto">
            Set your preferences above and click Generate Date Plan to get a midpoint-balanced local
            route you both can approve.
          </p>
        </div>
      ) : (
        <div className="rounded-card bg-surface border border-border p-5 sm:p-6 space-y-6">
          <div className="flex flex-wrap items-start justify-between gap-4 border-b border-border pb-5">
            <div className="space-y-1.5 max-w-xl">
              <div className="flex flex-wrap items-center gap-2">
                <Tag>v{currentPlan.version} • {currentPlan.preferred_date}</Tag>
                <Tag tone={currentPlan.itinerary.planner_mode === "gemini" ? "sage" : "default"}>
                  {currentPlan.itinerary.planner_mode === "gemini"
                    ? "Planned by Gemini"
                    : "Curated local guide"}
                </Tag>
                <Tag
                  tone={
                    currentPlan.status === "approved"
                      ? "success"
                      : currentPlan.status === "revision_requested"
                      ? "warning"
                      : "peach"
                  }
                >
                  {currentPlan.status.replace("_", " ")}
                </Tag>
              </div>
              <h3 className="font-serif text-2xl text-ink pt-1">{currentPlan.itinerary.title}</h3>
              <p className="text-[14px] text-muted-strong leading-relaxed">
                {currentPlan.itinerary.summary}
              </p>
            </div>

            <div className="rounded-card bg-canvas border border-border px-4 py-3 text-right shrink-0">
              <div className="text-xs font-medium text-muted-strong">Est. total for two</div>
              <div className="font-serif text-2xl text-ink flex items-center justify-end">
                <IndianRupee className="w-4 h-4" />
                {currentPlan.itinerary.total_estimated_cost_inr}
              </div>
              <div className="text-xs text-success font-medium">
                {currentPlan.itinerary.within_budget
                  ? `Within ₹${currentPlan.budget}`
                  : "Above budget"}
              </div>
            </div>
          </div>

          <div className="rounded-card bg-canvas border border-border p-4 grid sm:grid-cols-2 gap-3 text-[13px]">
            <div>
              <span className="text-xs text-muted-strong block">Balanced midpoint</span>
              <span className="font-medium text-ink inline-flex items-center gap-1.5 mt-0.5">
                <MapPin className="w-3.5 h-3.5 text-terracotta" />
                {currentPlan.itinerary.meeting_area}
              </span>
            </div>
            <div className="space-y-1 text-muted-strong">
              <div className="flex items-start gap-1.5">
                <Navigation className="w-3.5 h-3.5 text-terracotta shrink-0 mt-0.5" />
                <span>{currentPlan.itinerary.person_a_travel}</span>
              </div>
              <div className="flex items-start gap-1.5">
                <Navigation className="w-3.5 h-3.5 text-sage shrink-0 mt-0.5" />
                <span>{currentPlan.itinerary.person_b_travel}</span>
              </div>
            </div>
          </div>

          {/* Vertical Local-Guide Timeline */}
          <div className="relative pl-6 border-l border-border space-y-6">
            {currentPlan.itinerary.stops.map((stop) => {
              const stopImage =
                stop.photo_url ||
                FALLBACK_VENUE_IMAGES[stop.category] ||
                "/api/media/seed/venue_cafe_books.jpg";

              return (
                <div key={stop.venue_id} className="relative">
                  <span
                    className="absolute -left-[30px] top-1.5 w-3.5 h-3.5 rounded-full bg-terracotta border-2 border-surface"
                    aria-hidden="true"
                  />
                  <div className="rounded-card border border-border bg-surface overflow-hidden">
                    <div className="grid sm:grid-cols-12">
                      <div className="sm:col-span-5 relative aspect-[16/10] sm:aspect-auto bg-canvas border-b sm:border-b-0 sm:border-r border-border">
                        <img
                          src={resolveMediaUrl(stopImage)}
                          alt={stop.venue_name}
                          className="w-full h-full object-cover"
                        />
                        <span className="absolute top-2.5 left-2.5 px-2.5 py-1 rounded-control bg-surface/95 border border-border text-xs font-medium text-ink">
                          {stop.time_slot}
                        </span>
                      </div>
                      <div className="sm:col-span-7 p-4 sm:p-5 space-y-3">
                        <div className="flex items-start justify-between gap-2">
                          <div>
                            <p className="text-xs font-medium text-terracotta">
                              {stop.neighborhood} • <span className="capitalize">{stop.category}</span>
                            </p>
                            <h4 className="font-serif text-xl text-ink mt-0.5">{stop.venue_name}</h4>
                            <p className="text-xs text-muted-strong mt-0.5">{stop.address}</p>
                          </div>
                          <div className="text-right shrink-0">
                            <span className="text-[13px] font-semibold text-ink">
                              {stop.estimated_cost_inr === 0 ? "Free" : `~₹${stop.estimated_cost_inr}`}
                            </span>
                            <a
                              href={stop.maps_url}
                              target="_blank"
                              rel="noreferrer"
                              className="block mt-1 text-xs font-medium text-terracotta hover:underline inline-flex items-center gap-1"
                            >
                              Maps
                              <ExternalLink className="w-3 h-3" />
                            </a>
                          </div>
                        </div>

                        <div className="rounded-control bg-canvas border border-border p-3">
                          <p className="text-[11px] font-medium text-terracotta mb-0.5">Why this works</p>
                          <p className="text-[13px] text-ink leading-relaxed">{stop.why_recommended}</p>
                        </div>

                        <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-muted-strong">
                          <span className="inline-flex items-center gap-1">
                            <Clock className="w-3 h-3" />
                            {stop.opening_hours}
                          </span>
                          <span>{stop.travel_from_previous}</span>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>

          {/* Mutual Approval */}
          <div className="rounded-card bg-canvas border border-border p-4 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="font-serif text-lg text-ink">Mutual approval</span>
              <div className="flex flex-wrap gap-2">
                {currentPlan.votes.map((v) => (
                  <Tag key={v.user_id} tone={v.decision === "approved" ? "success" : "warning"}>
                    <CheckCircle2 className="w-3.5 h-3.5" />
                    {v.display_name}: {v.decision === "approved" ? "Approved" : "Requested tweaks"}
                  </Tag>
                ))}
              </div>
            </div>

            {currentPlan.status === "approved" ? (
              <div className="rounded-control bg-sage-soft border border-sage/35 text-success px-4 py-3 text-[13px] font-medium flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 shrink-0" />
                Both of you approved this itinerary — see you offline.
              </div>
            ) : (
              <div className="flex flex-wrap gap-2.5">
                <Button
                  variant="sage"
                  size="sm"
                  disabled={voteMut.isPending || myVote?.decision === "approved"}
                  onClick={() => voteMut.mutate({ planId: currentPlan.id, decision: "approved" })}
                >
                  <ThumbsUp className="w-3.5 h-3.5" />
                  {myVote?.decision === "approved" ? "Approved by you" : "Approve Itinerary"}
                </Button>
                <input
                  type="text"
                  value={changeNote}
                  onChange={(e) => setChangeNote(e.target.value)}
                  placeholder="Suggest a change..."
                  className="flex-1 min-w-[180px] rounded-control border border-border bg-surface px-3 py-1.5 text-xs text-ink"
                />
                <Button
                  variant="secondary"
                  size="sm"
                  disabled={voteMut.isPending}
                  onClick={() => {
                    voteMut.mutate({
                      planId: currentPlan.id,
                      decision: "request_changes",
                      note: changeNote.trim() || "Would like to adjust stops",
                    });
                    if (changeNote.trim()) setModNotes(changeNote.trim());
                  }}
                >
                  Request tweak
                </Button>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
