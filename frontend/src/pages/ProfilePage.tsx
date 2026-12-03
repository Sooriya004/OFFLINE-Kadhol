import { Link } from "react-router-dom";
import { Briefcase, Edit3, HeartHandshake, MapPin, Settings, ShieldCheck, Sparkles } from "lucide-react";
import { AppShell } from "../components/AppShell";
import { HingeVitalsStrip } from "../components/HingeVitalsStrip";
import { Button, Card, EditorialGallery, PromptCard, SectionHeader, Tag } from "../components/ui";
import { useAuth } from "../context/AuthContext";
import { INTENTION_LABELS } from "../lib/api";

export function ProfilePage() {
  const { profile, user, logout } = useAuth();

  if (!profile) {
    return (
      <AppShell>
        <div className="rounded-card bg-surface border border-border p-8 animate-pulse h-80" />
      </AppShell>
    );
  }

  return (
    <AppShell>
      <div className="space-y-8">
        <SectionHeader
          eyebrow="Your Profile"
          eyebrowTone="muted"
          title={`${profile.display_name}, ${profile.age}`}
          action={
            <div className="flex flex-wrap items-center gap-2">
              <Link to="/profile/edit">
                <Button variant="secondary" size="sm">
                  <Edit3 className="w-4 h-4" />
                  Edit Profile
                </Button>
              </Link>
              <Link to="/safety">
                <Button variant="secondary" size="sm">
                  <ShieldCheck className="w-4 h-4 text-sage" />
                  Safety
                </Button>
              </Link>
              <Link to="/settings">
                <Button variant="secondary" size="sm">
                  <Settings className="w-4 h-4" />
                  Settings
                </Button>
              </Link>
            </div>
          }
        />

        <Card className="p-6 sm:p-8 space-y-8">
          <div className="grid lg:grid-cols-12 gap-8 items-start">
            <div className="lg:col-span-5">
              <EditorialGallery photos={profile.photos} personName={profile.display_name} layout="split" />
            </div>

            <div className="lg:col-span-7 space-y-6">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex flex-wrap items-center gap-4 text-[13px] text-muted-strong">
                  <span className="inline-flex items-center gap-1.5">
                    <MapPin className="w-4 h-4 text-terracotta" />
                    {profile.location}
                  </span>
                  {profile.occupation_or_college && (
                    <span className="inline-flex items-center gap-1.5">
                      <Briefcase className="w-4 h-4 text-muted" />
                      {profile.occupation_or_college}
                    </span>
                  )}
                </div>

                <Tag>
                  <HeartHandshake className="w-3.5 h-3.5 text-terracotta" />
                  {INTENTION_LABELS[profile.relationship_intention] || profile.relationship_intention}
                </Tag>
              </div>

              <p className="text-[15px] text-ink/90 leading-[1.65]">{profile.bio || "Add a short bio."}</p>

              <HingeVitalsStrip profile={profile} />

              <div className="rounded-card bg-peach/30 border border-terracotta/25 p-4 flex flex-wrap items-center justify-between gap-3">
                <div>
                  <p className="text-xs font-medium text-terracotta inline-flex items-center gap-1.5">
                    <Sparkles className="w-3.5 h-3.5" />
                    Wavelength Match
                  </p>
                  <p className="text-[13px] text-ink mt-0.5">
                    Share your deeper nature with OFFLINE&apos;s AI Guide to unlock 1 weekly compatibility match.
                  </p>
                </div>
                <Link to="/ai-match">
                  <Button variant="secondary" size="sm">
                    Open AI Match
                  </Button>
                </Link>
              </div>

              <div className="space-y-4">
                <h2 className="font-serif text-xl text-ink">Prompts</h2>
                {profile.prompts.map((pr) => (
                  <PromptCard key={pr.id} question={pr.question} answer={pr.answer} />
                ))}
              </div>

              {profile.interests.length > 0 && (
                <div className="space-y-2.5">
                  <h2 className="font-serif text-xl text-ink">Interests</h2>
                  <div className="flex flex-wrap gap-2">
                    {profile.interests.map((item) => (
                      <Tag key={item.id}>{item.name}</Tag>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>

          <div className="pt-5 border-t border-border flex flex-wrap items-center justify-between gap-3 text-[13px] text-muted-strong">
            <span>
              Discovery range: Ages {profile.preferred_age_min}–{profile.preferred_age_max} • Within{" "}
              {profile.preferred_max_distance_km} km • {user?.email}
            </span>
            <button onClick={logout} className="font-medium text-terracotta hover:underline md:hidden">
              Sign out
            </button>
          </div>
        </Card>
      </div>
    </AppShell>
  );
}
