import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight, Check, MapPin, Sparkles, Upload } from "lucide-react";
import { EMPTY_HINGE_EXTRAS, HingeSetupFields, type HingeExtrasState } from "../components/HingeSetupFields";
import { Button, Card, FilterChip } from "../components/ui";
import { api, ApiError, INTENTION_LABELS, resolveMediaUrl } from "../lib/api";
import { useAuth } from "../context/AuthContext";
import type { InterestOut } from "../types/api";

export function OnboardingPage() {
  const { user, profile, refreshSession } = useAuth();
  const navigate = useNavigate();

  const [step, setStep] = useState<1 | 2 | 3>(1);
  const [displayName, setDisplayName] = useState(profile?.display_name || "");
  const [gender, setGender] = useState(profile?.gender || "woman");
  const [interestedIn, setInterestedIn] = useState(profile?.interested_in || "everyone");
  const [location, setLocation] = useState(profile?.location || "");
  const [locationConsent, setLocationConsent] = useState(true);
  const [occupation, setOccupation] = useState(profile?.occupation_or_college || "");
  const [intention, setIntention] = useState(profile?.relationship_intention || "meaningful_dating");
  const [hingeExtras, setHingeExtras] = useState<HingeExtrasState>(EMPTY_HINGE_EXTRAS);

  const [bio, setBio] = useState(profile?.bio || "");
  const [selectedInterests, setSelectedInterests] = useState<string[]>(
    profile?.interests.map((i) => i.name) || []
  );
  const [promptQ1, setPromptQ1] = useState("My ideal Sunday morning looks like...");
  const [promptA1, setPromptA1] = useState("");
  const [promptQ2, setPromptQ2] = useState("The quickest way to win me over is...");
  const [promptA2, setPromptA2] = useState("");
  const [ageMin, setAgeMin] = useState(20);
  const [ageMax, setAgeMax] = useState(32);
  const [maxDistance, setMaxDistance] = useState(50);

  const [uploading, setUploading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const { data: interests = [] } = useQuery({
    queryKey: ["interests"],
    queryFn: () => api.get<InterestOut[]>("/profiles/interests"),
  });

  const { data: promptSuggestions = [] } = useQuery({
    queryKey: ["prompt-suggestions"],
    queryFn: () => api.get<string[]>("/profiles/prompts/suggestions"),
  });

  const toggleInterest = (name: string) => {
    setSelectedInterests((prev) =>
      prev.includes(name) ? prev.filter((x) => x !== name) : prev.length < 10 ? [...prev, name] : prev
    );
  };

  const handlePhotoUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setError(null);
    setUploading(true);
    try {
      const form = new FormData();
      form.append("file", file);
      await api.post("/profiles/me/photos", form);
      await refreshSession();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not upload photograph.");
    } finally {
      setUploading(false);
    }
  };

  const handleCompleteLayer1 = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (!location.trim()) {
      setError("Enter your city or neighborhood so nearby matches and date plans work.");
      setStep(1);
      return;
    }
    if (bio.trim().length < 10) {
      setError("Write a short bio (at least 10 characters) so people know a bit about you.");
      return;
    }
    const prompts = [
      promptA1.trim().length >= 5 ? { question: promptQ1, answer: promptA1.trim(), display_order: 0 } : null,
      promptA2.trim().length >= 5 ? { question: promptQ2, answer: promptA2.trim(), display_order: 1 } : null,
    ].filter(Boolean);

    if (prompts.length === 0) {
      setError("Answer at least one prompt so someone has an easy conversation opener.");
      return;
    }

    setSaving(true);
    try {
      await api.put("/profiles/me", {
        display_name: displayName || user?.email?.split("@")[0] || "Member",
        bio,
        gender,
        pronouns: hingeExtras.pronouns || null,
        interested_in: interestedIn,
        location: location.trim(),
        hometown: hingeExtras.hometown || null,
        height_cm: hingeExtras.heightCm ? Number(hingeExtras.heightCm) : null,
        education_level: hingeExtras.educationLevel || null,
        languages: hingeExtras.languages || null,
        drinking: hingeExtras.drinking || null,
        smoking: hingeExtras.smoking || null,
        exercise: hingeExtras.exercise || null,
        pets: hingeExtras.pets || null,
        family_plans: hingeExtras.familyPlans || null,
        location_sharing_consent: locationConsent,
        relationship_intention: intention,
        occupation_or_college: occupation || null,
        preferred_age_min: ageMin,
        preferred_age_max: ageMax,
        preferred_max_distance_km: maxDistance,
        interest_names: selectedInterests,
        prompts,
        onboarding_completed: true,
      });
      await refreshSession();
      setStep(3); // Advance cleanly to Layer 2 invitation
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to save your profile.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="min-h-screen bg-canvas py-10 px-4">
      <Card className="max-w-2xl mx-auto p-6 sm:p-8">
        <div className="flex items-center justify-between mb-6">
          <div>
            <span className="text-[13px] font-medium text-terracotta">
              {step === 1
                ? "Layer 1 • Essentials & Lifestyle"
                : step === 2
                ? "Layer 1 • Story, Photos & Prompts"
                : "Layer 2 • Deeper Wavelength (Optional Now)"}
            </span>
            <h1 className="font-serif text-3xl text-ink mt-0.5">
              {step === 3 ? "Want us to get to know the real you?" : "Build your OFFLINE profile"}
            </h1>
          </div>
          <div className="flex gap-1.5">
            {[1, 2, 3].map((s) => (
              <div
                key={s}
                className={`w-7 h-1.5 rounded-full ${s <= step ? "bg-terracotta" : "bg-border"}`}
              />
            ))}
          </div>
        </div>

        {error && (
          <div className="mb-4 text-[13px] text-error bg-error/10 border border-error/25 rounded-control p-3">
            {error}
          </div>
        )}

        {step !== 3 ? (
          <form onSubmit={handleCompleteLayer1} className="space-y-6">
            {step === 1 && (
              <div className="space-y-5">
                <div className="grid sm:grid-cols-2 gap-3.5">
                  <div>
                    <label className="block text-[13px] font-medium text-ink mb-1.5">Display name</label>
                    <input
                      type="text"
                      required
                      value={displayName}
                      onChange={(e) => setDisplayName(e.target.value)}
                      className="w-full rounded-control border border-border bg-canvas px-3.5 py-2.5 text-sm text-ink"
                    />
                  </div>
                  <div>
                    <label className="block text-[13px] font-medium text-ink mb-1.5">Work or college</label>
                    <input
                      type="text"
                      value={occupation}
                      onChange={(e) => setOccupation(e.target.value)}
                      placeholder="e.g. Product Designer / MBA Student"
                      className="w-full rounded-control border border-border bg-canvas px-3.5 py-2.5 text-sm text-ink"
                    />
                  </div>
                </div>

                <div className="grid sm:grid-cols-3 gap-3">
                  <div>
                    <label className="block text-[13px] font-medium text-ink mb-1.5">I identify as</label>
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
                  <div>
                    <label className="block text-[13px] font-medium text-ink mb-1.5">Interested in</label>
                    <select
                      value={interestedIn}
                      onChange={(e) => setInterestedIn(e.target.value)}
                      className="w-full rounded-control border border-border bg-canvas px-3 py-2.5 text-sm text-ink"
                    >
                      <option value="everyone">Everyone</option>
                      <option value="women">Women</option>
                      <option value="men">Men</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-[13px] font-medium text-ink mb-1.5">Dating intention</label>
                    <select
                      value={intention}
                      onChange={(e) => setIntention(e.target.value)}
                      className="w-full rounded-control border border-border bg-canvas px-3 py-2.5 text-sm text-ink"
                    >
                      {Object.entries(INTENTION_LABELS).map(([k, v]) => (
                        <option key={k} value={k}>
                          {v}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>

                <div>
                  <label className="block text-[13px] font-medium text-ink mb-1.5">
                    City or neighborhood (approximate only)
                  </label>
                  <div className="relative">
                    <MapPin className="w-4 h-4 text-terracotta absolute left-3 top-3" />
                    <input
                      type="text"
                      required
                      value={location}
                      onChange={(e) => setLocation(e.target.value)}
                      placeholder="e.g. Indiranagar, Bengaluru • Bandra, Mumbai • Brooklyn, NY"
                      className="w-full rounded-control border border-border bg-canvas pl-9 pr-3.5 py-2.5 text-sm text-ink"
                    />
                  </div>
                </div>

                <div className="pt-2 border-t border-border">
                  <p className="text-[13px] font-medium text-muted-strong mb-3">
                    Vitals &amp; Lifestyle (just like Hinge essentials — fill what matters to you)
                  </p>
                  <HingeSetupFields value={hingeExtras} onChange={setHingeExtras} />
                </div>

                <label className="flex items-start gap-2.5 rounded-card bg-canvas border border-border p-4 text-[13px] text-ink cursor-pointer">
                  <input
                    type="checkbox"
                    checked={locationConsent}
                    onChange={(e) => setLocationConsent(e.target.checked)}
                    className="mt-0.5 rounded border-border text-terracotta"
                  />
                  <span>
                    Allow OFFLINE to use my approximate area (never exact street address) when calculating distance and balanced date midpoints.
                  </span>
                </label>

                <Button type="button" onClick={() => setStep(2)} className="w-full" size="lg">
                  Next: Story, Photos &amp; Prompts
                </Button>
              </div>
            )}

            {step === 2 && (
              <div className="space-y-5">
                <div>
                  <label className="block text-[13px] font-medium text-ink mb-1.5">Short bio</label>
                  <textarea
                    rows={3}
                    value={bio}
                    onChange={(e) => setBio(e.target.value)}
                    placeholder="Share how you like spending a slow Sunday and what draws you offline..."
                    className="w-full rounded-control border border-border bg-canvas px-3.5 py-2.5 text-sm text-ink"
                  />
                </div>

                <div>
                  <label className="block text-[13px] font-medium text-ink mb-2">
                    Profile photos ({profile?.photos.length || 0}/6)
                  </label>
                  <div className="flex flex-wrap items-center gap-3">
                    {profile?.photos.map((ph) => (
                      <img
                        key={ph.id}
                        src={resolveMediaUrl(ph.url)}
                        alt="Uploaded profile"
                        className="w-16 h-20 object-cover rounded-control border border-border"
                      />
                    ))}
                    <label className="w-16 h-20 rounded-control border border-dashed border-terracotta/50 bg-peach/35 flex flex-col items-center justify-center text-xs text-terracotta font-medium cursor-pointer hover:bg-peach/55">
                      <Upload className="w-4 h-4 mb-1" />
                      {uploading ? "..." : "Add"}
                      <input type="file" accept="image/jpeg,image/png,image/webp" className="hidden" onChange={handlePhotoUpload} />
                    </label>
                  </div>
                </div>

                <div>
                  <label className="block text-[13px] font-medium text-ink mb-2">
                    Interests ({selectedInterests.length}/10)
                  </label>
                  <div className="flex flex-wrap gap-2">
                    {interests.map((item) => {
                      const active = selectedInterests.includes(item.name);
                      return (
                        <FilterChip
                          key={item.id}
                          active={active}
                          onClick={() => toggleInterest(item.name)}
                        >
                          {active && <Check className="w-3.5 h-3.5" />}
                          {item.name}
                        </FilterChip>
                      );
                    })}
                  </div>
                </div>

                <div className="space-y-4 pt-1">
                  <div>
                    <label className="block text-[13px] font-medium text-ink mb-1.5">Prompt 1 (Required)</label>
                    <select
                      value={promptQ1}
                      onChange={(e) => setPromptQ1(e.target.value)}
                      className="w-full rounded-control border border-border bg-canvas px-3 py-2 text-[13px] mb-2"
                    >
                      {(promptSuggestions.length > 0 ? promptSuggestions : [promptQ1]).map((q) => (
                        <option key={q} value={q}>
                          {q}
                        </option>
                      ))}
                    </select>
                    <textarea
                      rows={2}
                      value={promptA1}
                      onChange={(e) => setPromptA1(e.target.value)}
                      placeholder="Give someone something specific to reply to..."
                      className="w-full rounded-control border border-border bg-canvas px-3.5 py-2 text-sm"
                    />
                  </div>

                  <div>
                    <label className="block text-[13px] font-medium text-ink mb-1.5">Prompt 2 (Optional)</label>
                    <select
                      value={promptQ2}
                      onChange={(e) => setPromptQ2(e.target.value)}
                      className="w-full rounded-control border border-border bg-canvas px-3 py-2 text-[13px] mb-2"
                    >
                      {(promptSuggestions.length > 0 ? promptSuggestions : [promptQ2]).map((q) => (
                        <option key={q} value={q}>
                          {q}
                        </option>
                      ))}
                    </select>
                    <textarea
                      rows={2}
                      value={promptA2}
                      onChange={(e) => setPromptA2(e.target.value)}
                      placeholder="Another conversation starter..."
                      className="w-full rounded-control border border-border bg-canvas px-3.5 py-2 text-sm"
                    />
                  </div>
                </div>

                <div className="grid grid-cols-3 gap-3">
                  <div>
                    <label className="block text-xs font-medium text-muted-strong mb-1">Min age</label>
                    <input
                      type="number"
                      min={18}
                      max={70}
                      value={ageMin}
                      onChange={(e) => setAgeMin(Number(e.target.value))}
                      className="w-full rounded-control border border-border bg-canvas px-3 py-2 text-sm"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-muted-strong mb-1">Max age</label>
                    <input
                      type="number"
                      min={18}
                      max={80}
                      value={ageMax}
                      onChange={(e) => setAgeMax(Number(e.target.value))}
                      className="w-full rounded-control border border-border bg-canvas px-3 py-2 text-sm"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-muted-strong mb-1">Max km</label>
                    <input
                      type="number"
                      min={1}
                      max={500}
                      value={maxDistance}
                      onChange={(e) => setMaxDistance(Number(e.target.value))}
                      className="w-full rounded-control border border-border bg-canvas px-3 py-2 text-sm"
                    />
                  </div>
                </div>

                <div className="flex gap-3 pt-2">
                  <Button type="button" variant="secondary" onClick={() => setStep(1)} className="flex-1">
                    Back
                  </Button>
                  <Button type="submit" disabled={saving} className="flex-1">
                    {saving ? "Saving profile..." : "Save & Continue"}
                  </Button>
                </div>
              </div>
            )}
          </form>
        ) : (
          /* Layer 2: Calm invitation to AI Wavelength Conversation */
          <div className="space-y-6 pt-2">
            <div className="rounded-card bg-peach/35 border border-terracotta/25 p-5 sm:p-6 space-y-3">
              <div className="inline-flex items-center gap-2 text-xs font-medium text-terracotta">
                <Sparkles className="w-4 h-4" />
                <span>Saved! Your public profile is live.</span>
              </div>
              <p className="text-[15px] text-ink leading-relaxed">
                Forms only capture facts. If you&apos;d like, have a warm 3-minute conversation with
                OFFLINE&apos;s Wavelength Guide about how you actually think, recharge, and love —
                we&apos;ll use it to improve your feed and send you <strong>one thoughtful AI match every week</strong>.
              </p>
              <p className="text-[13px] text-muted-strong">
                No rapid-fire questionnaires. Just natural reflection whenever you feel like talking.
              </p>
            </div>

            <div className="flex flex-col sm:flex-row gap-3">
              <Button
                className="flex-1"
                size="lg"
                onClick={() => navigate("/ai-match?autostart=1")}
              >
                <Sparkles className="w-4 h-4" />
                Start Wavelength Chat Now
              </Button>
              <Button
                variant="secondary"
                className="flex-1"
                size="lg"
                onClick={() => navigate("/discover")}
              >
                Do It Later — Go to Discover
                <ArrowRight className="w-4 h-4" />
              </Button>
            </div>
          </div>
        )}
      </Card>
    </div>
  );
}
