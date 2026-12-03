import React, { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, Check, Trash2, Upload } from "lucide-react";
import { AppShell } from "../components/AppShell";
import { EMPTY_HINGE_EXTRAS, HingeSetupFields, type HingeExtrasState } from "../components/HingeSetupFields";
import { Button, Card, FilterChip } from "../components/ui";
import { api, ApiError, INTENTION_LABELS, resolveMediaUrl } from "../lib/api";
import { useAuth } from "../context/AuthContext";
import type { InterestOut } from "../types/api";

export function EditProfilePage() {
  const { profile, refreshSession } = useAuth();
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const [displayName, setDisplayName] = useState("");
  const [bio, setBio] = useState("");
  const [gender, setGender] = useState("woman");
  const [interestedIn, setInterestedIn] = useState("everyone");
  const [location, setLocation] = useState("");
  const [occupation, setOccupation] = useState("");
  const [hingeExtras, setHingeExtras] = useState<HingeExtrasState>(EMPTY_HINGE_EXTRAS);
  const [intention, setIntention] = useState("meaningful_dating");
  const [locationConsent, setLocationConsent] = useState(true);
  const [ageMin, setAgeMin] = useState(20);
  const [ageMax, setAgeMax] = useState(30);
  const [maxDistance, setMaxDistance] = useState(50);
  const [selectedInterests, setSelectedInterests] = useState<string[]>([]);
  const [prompts, setPrompts] = useState<{ question: string; answer: string }[]>([
    { question: "I could talk for hours about...", answer: "" },
    { question: "My ideal Sunday morning looks like...", answer: "" },
  ]);
  const [photoCaption, setPhotoCaption] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [uploading, setUploading] = useState(false);

  const { data: interests = [] } = useQuery({
    queryKey: ["interests"],
    queryFn: () => api.get<InterestOut[]>("/profiles/interests"),
  });

  const { data: suggestions = [] } = useQuery({
    queryKey: ["prompt-suggestions"],
    queryFn: () => api.get<string[]>("/profiles/prompts/suggestions"),
  });

  useEffect(() => {
    if (!profile) return;
    setDisplayName(profile.display_name);
    setBio(profile.bio);
    setGender(profile.gender);
    setInterestedIn(profile.interested_in);
    setLocation(profile.location);
    setOccupation(profile.occupation_or_college || "");
    setHingeExtras({
      pronouns: profile.pronouns || "",
      hometown: profile.hometown || "",
      heightCm: profile.height_cm ? String(profile.height_cm) : "",
      educationLevel: profile.education_level || "",
      languages: profile.languages || "",
      drinking: profile.drinking || "",
      smoking: profile.smoking || "",
      exercise: profile.exercise || "",
      pets: profile.pets || "",
      familyPlans: profile.family_plans || "",
    });
    setIntention(profile.relationship_intention);
    setLocationConsent(profile.location_sharing_consent);
    setAgeMin(profile.preferred_age_min);
    setAgeMax(profile.preferred_age_max);
    setMaxDistance(profile.preferred_max_distance_km);
    setSelectedInterests(profile.interests.map((i) => i.name));
    if (profile.prompts.length > 0) {
      setPrompts(
        profile.prompts.map((p) => ({
          question: p.question,
          answer: p.answer,
        }))
      );
    }
  }, [profile]);

  const toggleInterest = (name: string) => {
    setSelectedInterests((prev) =>
      prev.includes(name) ? prev.filter((x) => x !== name) : prev.length < 10 ? [...prev, name] : prev
    );
  };

  const handleUploadPhoto = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setError(null);
    setUploading(true);
    try {
      const form = new FormData();
      form.append("file", file);
      if (photoCaption.trim()) form.append("caption", photoCaption.trim());
      await api.post("/profiles/me/photos", form);
      setPhotoCaption("");
      await refreshSession();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Upload failed.");
    } finally {
      setUploading(false);
    }
  };

  const handleDeletePhoto = async (photoId: string) => {
    await api.del(`/profiles/me/photos/${photoId}`);
    await refreshSession();
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSaving(true);
    try {
      const validPrompts = prompts
        .filter((p) => p.answer.trim().length >= 5)
        .map((p, idx) => ({ ...p, display_order: idx }));

      await api.put("/profiles/me", {
        display_name: displayName,
        bio,
        gender,
        pronouns: hingeExtras.pronouns || null,
        interested_in: interestedIn,
        location,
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
        prompts: validPrompts,
        onboarding_completed: true,
      });
      await refreshSession();
      queryClient.invalidateQueries({ queryKey: ["discovery"] });
      navigate("/profile");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save profile.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <AppShell>
      <div className="max-w-2xl mx-auto space-y-6">
        <Link to="/profile" className="inline-flex items-center gap-1.5 text-[13px] font-medium text-muted-strong hover:text-ink">
          <ArrowLeft className="w-4 h-4" />
          Back to profile
        </Link>

        <Card className="p-6 sm:p-8 space-y-7">
          <h1 className="font-serif text-3xl text-ink">Edit Profile</h1>
          {error && (
            <div className="text-[13px] text-error bg-error/10 border border-error/25 rounded-control p-3">
              {error}
            </div>
          )}

          {/* Photos manager */}
          <div className="space-y-3 pb-6 border-b border-border">
            <h2 className="font-serif text-xl text-ink">Photographs ({profile?.photos.length || 0}/6)</h2>
            <p className="text-[13px] text-muted-strong">EXIF GPS metadata is stripped automatically upon upload.</p>
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
              {profile?.photos.map((ph) => (
                <div key={ph.id} className="relative rounded-card overflow-hidden border border-border bg-canvas">
                  <img src={resolveMediaUrl(ph.url)} alt="Profile" className="w-full h-40 object-cover" />
                  <button
                    type="button"
                    onClick={() => void handleDeletePhoto(ph.id)}
                    className="absolute top-2 right-2 p-1.5 rounded-control bg-surface/95 border border-border text-error hover:bg-error hover:text-surface transition-colors"
                    title="Delete photo"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              ))}
            </div>

            {(profile?.photos.length || 0) < 6 && (
              <div className="flex flex-wrap gap-2.5 items-center pt-1">
                <input
                  type="text"
                  value={photoCaption}
                  onChange={(e) => setPhotoCaption(e.target.value)}
                  placeholder="Optional photo caption (e.g. Nagala sunrise)"
                  className="flex-1 min-w-[200px] rounded-control border border-border bg-canvas px-3 py-2 text-[13px] text-ink"
                />
                <label className="px-4 py-2 rounded-control border border-border bg-surface hover:bg-peach/40 text-[13px] font-medium cursor-pointer inline-flex items-center gap-1.5">
                  <Upload className="w-4 h-4 text-terracotta" />
                  {uploading ? "Uploading..." : "Upload Photo"}
                  <input type="file" accept="image/jpeg,image/png,image/webp" className="hidden" onChange={handleUploadPhoto} />
                </label>
              </div>
            )}
          </div>

          <form onSubmit={handleSave} className="space-y-5">
            <div className="grid sm:grid-cols-2 gap-4">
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
                  className="w-full rounded-control border border-border bg-canvas px-3.5 py-2.5 text-sm text-ink"
                />
              </div>
            </div>

            <div className="grid sm:grid-cols-3 gap-4">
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
                <label className="block text-[13px] font-medium text-ink mb-1.5">City / Neighborhood</label>
                <input
                  type="text"
                  required
                  value={location}
                  onChange={(e) => setLocation(e.target.value)}
                  placeholder="e.g. Bandra, Mumbai or Brooklyn, NY"
                  className="w-full rounded-control border border-border bg-canvas px-3 py-2.5 text-sm text-ink"
                />
              </div>
            </div>

            <div className="pt-2 border-t border-border">
              <p className="text-[13px] font-medium text-terracotta mb-3">Vitals &amp; Lifestyle</p>
              <HingeSetupFields value={hingeExtras} onChange={setHingeExtras} />
            </div>

            <div>
              <label className="block text-[13px] font-medium text-ink mb-1.5">Relationship intention</label>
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

            <div>
              <label className="block text-[13px] font-medium text-ink mb-1.5">Bio</label>
              <textarea
                rows={3}
                required
                minLength={10}
                value={bio}
                onChange={(e) => setBio(e.target.value)}
                className="w-full rounded-control border border-border bg-canvas px-3.5 py-2.5 text-sm text-ink"
              />
            </div>

            <div>
              <label className="block text-[13px] font-medium text-ink mb-2">Interests</label>
              <div className="flex flex-wrap gap-2">
                {interests.map((item) => {
                  const active = selectedInterests.includes(item.name);
                  return (
                    <FilterChip key={item.id} active={active} onClick={() => toggleInterest(item.name)}>
                      {active && <Check className="w-3.5 h-3.5" />}
                      {item.name}
                    </FilterChip>
                  );
                })}
              </div>
            </div>

            <div className="space-y-3">
              <label className="block text-[13px] font-medium text-ink">Prompts</label>
              {prompts.map((pr, idx) => (
                <div key={idx} className="rounded-card bg-canvas border border-border p-4 space-y-2.5">
                  <select
                    value={pr.question}
                    onChange={(e) => {
                      const next = [...prompts];
                      next[idx].question = e.target.value;
                      setPrompts(next);
                    }}
                    className="w-full rounded-control border border-border bg-surface px-3 py-2 text-[13px]"
                  >
                    {(suggestions.length > 0 ? suggestions : [pr.question]).map((s) => (
                      <option key={s} value={s}>
                        {s}
                      </option>
                    ))}
                  </select>
                  <textarea
                    rows={2}
                    value={pr.answer}
                    onChange={(e) => {
                      const next = [...prompts];
                      next[idx].answer = e.target.value;
                      setPrompts(next);
                    }}
                    className="w-full rounded-control border border-border bg-surface px-3 py-2 text-sm"
                  />
                </div>
              ))}
            </div>

            <Button type="submit" disabled={saving} className="w-full" size="lg">
              {saving ? "Saving..." : "Save Profile"}
            </Button>
          </form>
        </Card>
      </div>
    </AppShell>
  );
}
