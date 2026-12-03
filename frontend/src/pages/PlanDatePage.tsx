import React, { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ArrowLeft,
  CalendarHeart,
  CheckCircle2,
  Clock,
  ExternalLink,
  IndianRupee,
  Info,
  MapPin,
  Navigation,
  RefreshCw,
  ThumbsUp,
} from "lucide-react";
import { AppShell } from "../components/AppShell";
import { Button, Card, FilterChip, SectionHeader, Tag } from "../components/ui";
import { api, ApiError, resolveMediaUrl } from "../lib/api";
import { useAuth } from "../context/AuthContext";
import type { ConversationOut, ConversationsListResponse, DatePlanOut } from "../types/api";

const ACTIVITY_CHIPS = ["cafes", "books", "art", "board games", "walk", "beach", "culture"];
const FOOD_CHIPS = ["veg", "non-veg", "south indian", "continental", "coffee", "desserts"];
const CHENNAI_AREAS = [
  "Velachery, Chennai",
  "Anna Nagar, Chennai",
  "Nungambakkam, Chennai",
  "Besant Nagar, Chennai",
  "Adyar, Chennai",
  "Mylapore, Chennai",
  "Alwarpet, Chennai",
  "T. Nagar, Chennai",
  "Thiruvanmiyur, Chennai",
  "Kilpauk, Chennai",
  "Guindy, Chennai",
];

const FALLBACK_VENUE_IMAGES: Record<string, string> = {
  cafe: "/api/media/seed/venue_cafe_books.jpg",
  walk: "/api/media/seed/venue_botanical_walk.jpg",
  activity: "/api/media/seed/venue_boardgames_bistro.jpg",
  dinner: "/api/media/seed/venue_south_indian_dinner.jpg",
  dessert: "/api/media/seed/venue_garden_courtyard.jpg",
};

export function PlanDatePage() {
  const { conversationId } = useParams<{ conversationId?: string }>();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { user, profile } = useAuth();

  const { data: convData } = useQuery({
    queryKey: ["conversations"],
    queryFn: () => api.get<ConversationsListResponse>("/conversations"),
  });

  const activeChats = (convData?.conversations || []).filter((c) => c.status !== "closed");
  const selectedConv: ConversationOut | undefined = conversationId
    ? convData?.conversations.find((c) => c.id === conversationId)
    : activeChats[0];

  const targetConvId = conversationId || selectedConv?.id;

  const { data: convPlans = [], isLoading: plansLoading } = useQuery({
    queryKey: ["date-plans", targetConvId],
    queryFn: () => api.get<DatePlanOut[]>(`/conversations/${targetConvId}/date-plans`),
    enabled: !!targetConvId,
  });

  const { data: allPlans = [] } = useQuery({
    queryKey: ["date-plans", "all"],
    queryFn: () => api.get<DatePlanOut[]>("/date-plans"),
    enabled: !conversationId,
  });

  const [preferredDate, setPreferredDate] = useState("Saturday Evening");
  const [timeRange, setTimeRange] = useState("6:00 PM - 9:30 PM");
  const [personAArea, setPersonAArea] = useState(profile?.location || "Velachery, Chennai");
  const [personBArea, setPersonBArea] = useState("Anna Nagar, Chennai");
  const [budgetInr, setBudgetInr] = useState(1000);
  const [activities, setActivities] = useState<string[]>(["cafes", "books", "walk"]);
  const [foods, setFoods] = useState<string[]>(["veg", "casual dining"]);
  const [atmosphere, setAtmosphere] = useState("casual and relaxed");
  const [travelPref, setTravelPref] = useState("metro or short auto ride");
  const [modNotes, setModNotes] = useState("");
  const [changeNote, setChangeNote] = useState("");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (profile?.location) {
      setPersonAArea(profile.location);
    }
    if (selectedConv) {
      if (selectedConv.both_location_consented && selectedConv.other_user.location) {
        setPersonBArea(selectedConv.other_user.location);
      }
    }
  }, [profile?.location, selectedConv]);

  const generateMut = useMutation({
    mutationFn: () =>
      api.post<DatePlanOut>("/date-plans/generate", {
        conversation_id: targetConvId,
        preferred_date: preferredDate,
        time_range: timeRange,
        person_a_area: personAArea,
        person_b_area: personBArea,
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
      queryClient.invalidateQueries({ queryKey: ["date-plans"] });
      queryClient.invalidateQueries({ queryKey: ["messages", targetConvId] });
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
      queryClient.invalidateQueries({ queryKey: ["date-plans"] });
      queryClient.invalidateQueries({ queryKey: ["messages", targetConvId] });
    },
    onError: (err) => setError(err instanceof ApiError ? err.message : "Could not record vote."),
  });

  const toggleChip = (list: string[], setter: (v: string[]) => void, item: string) => {
    setter(list.includes(item) ? list.filter((x) => x !== item) : [...list, item]);
  };

  const handleGenerate = (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (!targetConvId) {
      setError("Select an active conversation first.");
      return;
    }
    generateMut.mutate();
  };

  const currentPlan = convPlans[0];
  const myVote = currentPlan?.votes.find((v) => v.user_id === user?.id);

  return (
    <AppShell>
      <div className="space-y-8">
        <div>
          {conversationId && (
            <Link
              to={`/connect/${conversationId}`}
              className="inline-flex items-center gap-1.5 text-[13px] font-medium text-muted-strong hover:text-ink mb-3"
            >
              <ArrowLeft className="w-4 h-4" />
              Back to chat with {selectedConv?.other_user.display_name || "match"}
            </Link>
          )}
          <SectionHeader
            eyebrow="Chennai Local Guide • Plan a Date"
            title={
              selectedConv
                ? `An evening out with ${selectedConv.other_user.display_name}`
                : "Turn conversations into real dates"
            }
            subtitle="We pick a balanced midpoint between your neighborhoods, check real Chennai spots within budget, and build an unhurried route you both approve."
            action={
              !conversationId && activeChats.length > 0 ? (
                <div className="flex items-center gap-2">
                  <label className="text-[13px] text-muted-strong font-medium">Planning with:</label>
                  <select
                    value={targetConvId || ""}
                    onChange={(e) => navigate(`/connect/${e.target.value}/plan`)}
                    className="rounded-control border border-border bg-surface px-3.5 py-2 text-[13px] font-medium text-ink"
                  >
                    {activeChats.map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.other_user.display_name} ({c.other_user.location})
                      </option>
                    ))}
                  </select>
                </div>
              ) : undefined
            }
          />
        </div>

        {!targetConvId ? (
          <Card className="p-10 text-center space-y-4">
            <CalendarHeart className="w-8 h-8 text-terracotta mx-auto" />
            <h2 className="font-serif text-2xl text-ink">Start a conversation first</h2>
            <p className="text-[15px] text-muted-strong max-w-md mx-auto">
              OFFLINE plans real-world dates between matched users in an active conversation.
            </p>
            <div className="pt-1">
              <Link to="/connect">
                <Button size="sm">Go to Connect</Button>
              </Link>
            </div>
          </Card>
        ) : (
          <div className="grid lg:grid-cols-12 gap-8 items-start">
            {/* Local Guide Planner Form */}
            <form
              onSubmit={handleGenerate}
              className="lg:col-span-5 rounded-card bg-surface border border-border p-5 sm:p-6 space-y-5"
            >
              <div>
                <h2 className="font-serif text-2xl text-ink">Shape your outing</h2>
                <p className="text-[13px] text-muted-strong mt-1">
                  Adjust timing, neighborhoods, and quiet preferences.
                </p>
              </div>

              {error && (
                <div className="text-[13px] text-error bg-error/10 border border-error/25 rounded-control p-3">
                  {error}
                </div>
              )}

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-[13px] font-medium text-ink mb-1.5">Preferred day</label>
                  <input
                    type="text"
                    required
                    value={preferredDate}
                    onChange={(e) => setPreferredDate(e.target.value)}
                    placeholder="Saturday Evening"
                    className="w-full rounded-control border border-border bg-canvas px-3 py-2 text-[13px] text-ink"
                  />
                </div>
                <div>
                  <label className="block text-[13px] font-medium text-ink mb-1.5">Time window</label>
                  <input
                    type="text"
                    required
                    value={timeRange}
                    onChange={(e) => setTimeRange(e.target.value)}
                    placeholder="6:00 PM - 9:30 PM"
                    className="w-full rounded-control border border-border bg-canvas px-3 py-2 text-[13px] text-ink"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-[13px] font-medium text-ink mb-1.5">Your neighborhood</label>
                  <select
                    value={personAArea}
                    onChange={(e) => setPersonAArea(e.target.value)}
                    className="w-full rounded-control border border-border bg-canvas px-2.5 py-2 text-[13px] text-ink"
                  >
                    {CHENNAI_AREAS.map((a) => (
                      <option key={a} value={a}>
                        {a}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-[13px] font-medium text-ink mb-1.5">
                    {selectedConv?.other_user.display_name}&apos;s area
                  </label>
                  <select
                    value={personBArea}
                    onChange={(e) => setPersonBArea(e.target.value)}
                    className="w-full rounded-control border border-border bg-canvas px-2.5 py-2 text-[13px] text-ink"
                  >
                    {CHENNAI_AREAS.map((a) => (
                      <option key={a} value={a}>
                        {a}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              {selectedConv && !selectedConv.both_location_consented && (
                <p className="text-xs text-muted-strong bg-canvas rounded-control p-3 border border-border">
                  Location auto-sharing is off for privacy — pick approximate neighborhoods manually above.
                </p>
              )}

              <div>
                <div className="flex justify-between text-[13px] font-medium text-ink mb-1.5">
                  <span>Combined budget (for two)</span>
                  <span className="text-terracotta font-semibold">₹{budgetInr}</span>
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
                <div className="flex justify-between text-xs text-muted mt-1">
                  <span>₹400</span>
                  <span>₹1,000 sweet spot</span>
                  <span>₹4,000</span>
                </div>
              </div>

              <div>
                <label className="block text-[13px] font-medium text-ink mb-2">Activities</label>
                <div className="flex flex-wrap gap-2">
                  {ACTIVITY_CHIPS.map((c) => (
                    <FilterChip
                      key={c}
                      active={activities.includes(c)}
                      onClick={() => toggleChip(activities, setActivities, c)}
                      className="capitalize"
                    >
                      {c}
                    </FilterChip>
                  ))}
                </div>
              </div>

              <div>
                <label className="block text-[13px] font-medium text-ink mb-2">Food preferences</label>
                <div className="flex flex-wrap gap-2">
                  {FOOD_CHIPS.map((c) => (
                    <FilterChip
                      key={c}
                      accent="sage"
                      active={foods.includes(c)}
                      onClick={() => toggleChip(foods, setFoods, c)}
                      className="capitalize"
                    >
                      {c}
                    </FilterChip>
                  ))}
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-[13px] font-medium text-ink mb-1.5">Atmosphere</label>
                  <select
                    value={atmosphere}
                    onChange={(e) => setAtmosphere(e.target.value)}
                    className="w-full rounded-control border border-border bg-canvas px-2.5 py-2 text-[13px] text-ink"
                  >
                    <option value="casual and relaxed">Casual & relaxed</option>
                    <option value="quiet and intimate">Quiet & conversational</option>
                    <option value="playful and lively">Playful & lively</option>
                    <option value="artsy and creative">Artsy & creative</option>
                  </select>
                </div>
                <div>
                  <label className="block text-[13px] font-medium text-ink mb-1.5">Travel style</label>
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

              <div>
                <label className="block text-[13px] font-medium text-ink mb-1.5">
                  Adjustments or notes (optional)
                </label>
                <input
                  type="text"
                  value={modNotes}
                  onChange={(e) => setModNotes(e.target.value)}
                  placeholder="e.g. Prefer Besant Nagar sunset or quieter dinner"
                  className="w-full rounded-control border border-border bg-canvas px-3 py-2 text-[13px] text-ink"
                />
              </div>

              <Button type="submit" disabled={generateMut.isPending} className="w-full" size="lg">
                <RefreshCw className={`w-4 h-4 ${generateMut.isPending ? "animate-spin" : ""}`} />
                {generateMut.isPending
                  ? "Composing local guide..."
                  : currentPlan
                  ? "Compose New Itinerary"
                  : "Build Local Date Guide"}
              </Button>
            </form>

            {/* Local Guide Editorial Itinerary */}
            <div className="lg:col-span-7 space-y-6">
              {plansLoading ? (
                <div className="rounded-card bg-surface border border-border p-8 animate-pulse h-96" />
              ) : !currentPlan ? (
                <Card className="p-10 text-center space-y-3">
                  <CalendarHeart className="w-8 h-8 text-terracotta mx-auto" />
                  <h3 className="font-serif text-2xl text-ink">No itinerary composed yet</h3>
                  <p className="text-[15px] text-muted-strong max-w-md mx-auto leading-relaxed">
                    Choose your neighborhoods, budget, and vibe on the left. We&apos;ll map out a thoughtful
                    multi-stop Chennai guide you can both review together.
                  </p>
                </Card>
              ) : (
                <Card className="p-5 sm:p-8 space-y-7">
                  {/* Provenance Banner */}
                  {currentPlan.itinerary.is_demo_mode ? (
                    <div className="rounded-card bg-canvas border border-border p-4 text-[13px] text-muted-strong flex items-start gap-3">
                      <Info className="w-4 h-4 text-terracotta shrink-0 mt-0.5" />
                      <div>
                        <span className="font-medium text-ink block mb-0.5">
                          Curated Chennai Demo Catalog ({currentPlan.itinerary.data_source} •{" "}
                          {currentPlan.itinerary.planner_mode})
                        </span>
                        <span>{currentPlan.itinerary.demo_notice}</span>
                      </div>
                    </div>
                  ) : (
                    <div className="rounded-card bg-sage-soft border border-sage/35 p-3.5 text-[13px] text-success font-medium">
                      Live Places + AI Engine ({currentPlan.itinerary.data_source} •{" "}
                      {currentPlan.itinerary.planner_mode})
                    </div>
                  )}

                  {/* Editorial Magazine Header */}
                  <div className="flex flex-wrap items-start justify-between gap-4 border-b border-border pb-6">
                    <div className="space-y-2 max-w-xl">
                      <div className="flex flex-wrap items-center gap-2">
                        <Tag tone="default">
                          Edition v{currentPlan.version} • {currentPlan.preferred_date}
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
                      <h2 className="font-serif text-2xl sm:text-3xl text-ink leading-tight">
                        {currentPlan.itinerary.title}
                      </h2>
                      <p className="text-[15px] text-muted-strong leading-relaxed">
                        {currentPlan.itinerary.summary}
                      </p>
                    </div>

                    <div className="rounded-card bg-canvas border border-border px-4 py-3 text-right shrink-0">
                      <div className="text-xs font-medium text-muted-strong">Estimated total for two</div>
                      <div className="font-serif text-2xl text-ink flex items-center justify-end mt-0.5">
                        <IndianRupee className="w-4 h-4" />
                        {currentPlan.itinerary.total_estimated_cost_inr}
                      </div>
                      <div className="text-xs text-success font-medium mt-0.5">
                        {currentPlan.itinerary.within_budget
                          ? `Within ₹${currentPlan.budget} budget`
                          : "Above budget"}
                      </div>
                    </div>
                  </div>

                  {/* Route & Midpoint Summary */}
                  <div className="rounded-card bg-canvas border border-border p-4 sm:p-5 grid sm:grid-cols-2 gap-4 text-[13px]">
                    <div>
                      <span className="text-xs font-medium text-muted-strong block mb-1">
                        Balanced neighborhood midpoint
                      </span>
                      <span className="font-medium text-ink inline-flex items-center gap-1.5 text-[15px]">
                        <MapPin className="w-4 h-4 text-terracotta" />
                        {currentPlan.itinerary.meeting_area}
                      </span>
                    </div>
                    <div className="space-y-1.5 text-muted-strong">
                      <div className="flex items-start gap-2">
                        <Navigation className="w-3.5 h-3.5 text-terracotta shrink-0 mt-1" />
                        <span>{currentPlan.itinerary.person_a_travel}</span>
                      </div>
                      <div className="flex items-start gap-2">
                        <Navigation className="w-3.5 h-3.5 text-sage shrink-0 mt-1" />
                        <span>{currentPlan.itinerary.person_b_travel}</span>
                      </div>
                    </div>
                  </div>

                  {/* Vertical Editorial Timeline with Venue Photography */}
                  <div className="relative pl-6 sm:pl-7 border-l border-border space-y-8">
                    {currentPlan.itinerary.stops.map((stop) => {
                      const stopImage =
                        stop.photo_url ||
                        FALLBACK_VENUE_IMAGES[stop.category] ||
                        "/api/media/seed/venue_cafe_books.jpg";

                      return (
                        <div key={stop.venue_id} className="relative">
                          {/* Timeline Marker */}
                          <span
                            className="absolute -left-[31px] sm:-left-[35px] top-1.5 w-3.5 h-3.5 rounded-full bg-terracotta border-2 border-surface"
                            aria-hidden="true"
                          />

                          <div className="rounded-card border border-border bg-surface overflow-hidden transition-shadow duration-200 hover:shadow-subtle">
                            {/* Venue Local Guide Photography */}
                            <div className="relative aspect-[16/9] bg-canvas border-b border-border overflow-hidden">
                              <img
                                src={resolveMediaUrl(stopImage)}
                                alt={stop.venue_name}
                                className="w-full h-full object-cover object-center"
                              />
                              <div className="absolute top-3 left-3 flex items-center gap-2">
                                <span className="px-3 py-1 rounded-control bg-surface/95 border border-border text-xs font-medium text-ink">
                                  {stop.time_slot}
                                </span>
                                <span className="px-3 py-1 rounded-control bg-surface/95 border border-border text-xs font-medium text-muted-strong capitalize">
                                  {stop.category}
                                </span>
                              </div>
                            </div>

                            {/* Venue Details */}
                            <div className="p-5 space-y-4">
                              <div className="flex flex-wrap items-start justify-between gap-3">
                                <div>
                                  <p className="text-xs font-medium text-terracotta">{stop.neighborhood}</p>
                                  <h3 className="font-serif text-2xl text-ink mt-0.5">{stop.venue_name}</h3>
                                  <p className="text-[13px] text-muted-strong mt-1">{stop.address}</p>
                                </div>

                                <div className="text-right">
                                  <span className="text-sm font-semibold text-ink">
                                    {stop.estimated_cost_inr === 0
                                      ? "Free entry"
                                      : `~₹${stop.estimated_cost_inr} for two`}
                                  </span>
                                  <div className="mt-1">
                                    <a
                                      href={stop.maps_url}
                                      target="_blank"
                                      rel="noreferrer"
                                      className="inline-flex items-center gap-1 text-[13px] font-medium text-terracotta hover:text-terracotta-hover underline underline-offset-4"
                                    >
                                      View on Maps
                                      <ExternalLink className="w-3.5 h-3.5" />
                                    </a>
                                  </div>
                                </div>
                              </div>

                              {/* Warm "Why this works" Editorial Note */}
                              <div className="rounded-control bg-canvas border border-border p-4">
                                <p className="text-xs font-medium text-terracotta mb-1">Why this works</p>
                                <p className="text-[14px] text-ink leading-relaxed">{stop.why_recommended}</p>
                              </div>

                              {/* Timing & Route Transition */}
                              <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-muted-strong pt-1 border-t border-border/70">
                                <span className="inline-flex items-center gap-1.5">
                                  <Clock className="w-3.5 h-3.5 text-muted" />
                                  {stop.opening_hours}
                                </span>
                                <span className="inline-flex items-center gap-1.5">
                                  <Navigation className="w-3.5 h-3.5 text-sage" />
                                  {stop.travel_from_previous}
                                </span>
                              </div>
                            </div>
                          </div>
                        </div>
                      );
                    })}
                  </div>

                  {/* Mutual Approval Panel */}
                  <div className="rounded-card bg-canvas border border-border p-5 space-y-4">
                    <div className="flex flex-wrap items-center justify-between gap-3">
                      <h3 className="font-serif text-xl text-ink">Mutual approval</h3>
                      <div className="flex flex-wrap gap-2">
                        {currentPlan.votes.map((v) => (
                          <Tag
                            key={v.user_id}
                            tone={v.decision === "approved" ? "success" : "warning"}
                          >
                            <CheckCircle2 className="w-3.5 h-3.5" />
                            {v.display_name}: {v.decision === "approved" ? "Approved" : "Requested tweaks"}
                          </Tag>
                        ))}
                      </div>
                    </div>

                    {currentPlan.status === "approved" ? (
                      <div className="rounded-control bg-sage-soft border border-sage/40 text-success px-4 py-3.5 text-sm font-medium flex items-center gap-2.5">
                        <CheckCircle2 className="w-5 h-5 shrink-0" />
                        Both of you approved this itinerary — see you offline.
                      </div>
                    ) : (
                      <div className="flex flex-wrap gap-3">
                        <Button
                          variant="sage"
                          disabled={voteMut.isPending || myVote?.decision === "approved"}
                          onClick={() =>
                            voteMut.mutate({ planId: currentPlan.id, decision: "approved" })
                          }
                        >
                          <ThumbsUp className="w-4 h-4" />
                          {myVote?.decision === "approved" ? "You approved this plan" : "Approve Itinerary"}
                        </Button>

                        <div className="flex-1 min-w-[240px] flex gap-2">
                          <input
                            type="text"
                            value={changeNote}
                            onChange={(e) => setChangeNote(e.target.value)}
                            placeholder="Suggest a tweak (e.g. Besant Nagar or later start)..."
                            className="flex-1 rounded-control border border-border bg-surface px-3.5 py-2 text-[13px] text-ink"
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
                      </div>
                    )}

                    <p className="text-xs text-muted">{currentPlan.itinerary.booking_notice}</p>
                  </div>
                </Card>
              )}

              {!conversationId && allPlans.length > 1 && (
                <Card className="space-y-3">
                  <h3 className="font-serif text-xl text-ink">Previous & other plans</h3>
                  <div className="space-y-2">
                    {allPlans.map((p) => (
                      <Link
                        key={p.id}
                        to={`/connect/${p.conversation_id}/plan`}
                        className="flex items-center justify-between rounded-control bg-canvas border border-border px-4 py-3 text-[13px] hover:border-ink/40 transition-colors"
                      >
                        <span className="font-medium text-ink">
                          v{p.version} — {p.itinerary.title}
                        </span>
                        <span className="capitalize text-muted-strong font-medium">{p.status}</span>
                      </Link>
                    ))}
                  </div>
                </Card>
              )}
            </div>
          </div>
        )}
      </div>
    </AppShell>
  );
}
