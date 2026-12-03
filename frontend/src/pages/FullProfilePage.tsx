import { useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { ArrowLeft, Briefcase, Flag, HeartHandshake, MapPin, MessageSquarePlus } from "lucide-react";
import { AppShell } from "../components/AppShell";
import { HingeVitalsStrip } from "../components/HingeVitalsStrip";
import { LikeComposerModal } from "../components/LikeComposerModal";
import { SafetyModal } from "../components/SafetyModal";
import { Button, Card, EditorialGallery, PromptCard, Tag } from "../components/ui";
import { api, INTENTION_LABELS } from "../lib/api";
import { useAuth } from "../context/AuthContext";
import type { ProfilePublicOut } from "../types/api";

export function FullProfilePage() {
  const { userId } = useParams<{ userId: string }>();
  const navigate = useNavigate();
  const { user } = useAuth();

  const [showSafety, setShowSafety] = useState(false);
  const [noteSuccess, setNoteSuccess] = useState(false);
  const [noteTarget, setNoteTarget] = useState<{
    targetType: "prompt" | "photo" | "profile";
    targetId?: string;
    targetPreview: string;
  } | null>(null);

  const { data: profile, isLoading, error } = useQuery({
    queryKey: ["profile", userId],
    queryFn: () => api.get<ProfilePublicOut>(`/profiles/${userId}`),
    enabled: !!userId,
  });

  if (isLoading) {
    return (
      <AppShell>
        <div className="rounded-card bg-surface border border-border p-8 animate-pulse h-96" />
      </AppShell>
    );
  }

  if (error || !profile) {
    return (
      <AppShell>
        <Card className="p-8 text-center space-y-3">
          <p className="text-sm text-ink">This profile is unavailable.</p>
          <Button variant="tertiary" onClick={() => navigate(-1)}>
            Go back
          </Button>
        </Card>
      </AppShell>
    );
  }

  const isOwn = user?.id === profile.user_id;

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex items-center justify-between">
          <button
            onClick={() => navigate(-1)}
            className="inline-flex items-center gap-1.5 text-[13px] font-medium text-muted-strong hover:text-ink transition-colors"
          >
            <ArrowLeft className="w-4 h-4" />
            Back
          </button>

          {!isOwn && (
            <button
              onClick={() => setShowSafety(true)}
              className="inline-flex items-center gap-1.5 text-[13px] font-medium text-muted-strong hover:text-error transition-colors"
            >
              <Flag className="w-3.5 h-3.5" />
              Report or block
            </button>
          )}
        </div>

        {noteSuccess && (
          <div className="rounded-card bg-sage-soft border border-sage/35 p-4 text-sm text-success">
            Your contextual note was sent to {profile.display_name}.
          </div>
        )}

        <Card className="p-5 sm:p-8 space-y-8">
          <div className="grid lg:grid-cols-12 gap-8 items-start">
            <div className="lg:col-span-5">
              <EditorialGallery
                photos={profile.photos}
                personName={profile.display_name}
                layout="split"
                onCommentPhoto={
                  !isOwn
                    ? (photo) =>
                        setNoteTarget({
                          targetType: "photo",
                          targetId: photo.id,
                          targetPreview: photo.caption || `${profile.display_name}'s photo`,
                        })
                    : undefined
                }
              />
            </div>

            <div className="lg:col-span-7 space-y-7">
              <div className="space-y-3">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <h1 className="font-serif text-3xl sm:text-4xl text-ink">
                      {profile.display_name}, {profile.age}
                    </h1>
                    <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-[13px] text-muted-strong mt-2">
                      <span className="inline-flex items-center gap-1.5">
                        <MapPin className="w-4 h-4 text-terracotta" />
                        {profile.location}
                        {profile.approximate_distance_km != null
                          ? ` (~${profile.approximate_distance_km} km away)`
                          : ""}
                      </span>
                      {profile.occupation_or_college && (
                        <span className="inline-flex items-center gap-1.5">
                          <Briefcase className="w-4 h-4 text-muted" />
                          {profile.occupation_or_college}
                        </span>
                      )}
                    </div>
                  </div>

                  <Tag tone="peach">
                    <HeartHandshake className="w-3.5 h-3.5 text-terracotta" />
                    {INTENTION_LABELS[profile.relationship_intention] || profile.relationship_intention}
                  </Tag>
                </div>

                <p className="text-base text-ink/90 leading-[1.65] pt-2">{profile.bio}</p>
                <HingeVitalsStrip profile={profile} />
              </div>

              <div className="space-y-4">
                <h2 className="font-serif text-xl text-ink">In their words</h2>
                {profile.prompts.map((prompt) => (
                  <PromptCard
                    key={prompt.id}
                    question={prompt.question}
                    answer={prompt.answer}
                    onComment={
                      !isOwn
                        ? () =>
                            setNoteTarget({
                              targetType: "prompt",
                              targetId: prompt.id,
                              targetPreview: prompt.question,
                            })
                        : undefined
                    }
                    actionLabel="Reply to this prompt"
                  />
                ))}
              </div>

              {profile.interests.length > 0 && (
                <div className="space-y-2.5">
                  <h2 className="font-serif text-xl text-ink">Interests</h2>
                  <div className="flex flex-wrap gap-2">
                    {profile.interests.map((interest) => (
                      <Tag key={interest.id}>{interest.name}</Tag>
                    ))}
                  </div>
                </div>
              )}

              {!isOwn && (
                <div className="pt-4 border-t border-border flex justify-end">
                  <Button
                    onClick={() =>
                      setNoteTarget({
                        targetType: "profile",
                        targetPreview: `${profile.display_name} in ${profile.location}`,
                      })
                    }
                  >
                    <MessageSquarePlus className="w-4 h-4" />
                    Write a Note to {profile.display_name}
                  </Button>
                </div>
              )}
            </div>
          </div>
        </Card>
      </div>

      {noteTarget && (
        <LikeComposerModal
          receiverId={profile.user_id}
          receiverName={profile.display_name}
          targetType={noteTarget.targetType}
          targetId={noteTarget.targetId}
          targetPreview={noteTarget.targetPreview}
          onClose={() => setNoteTarget(null)}
          onSuccess={() => {
            setNoteTarget(null);
            setNoteSuccess(true);
          }}
        />
      )}

      {showSafety && (
        <SafetyModal
          targetUserId={profile.user_id}
          targetName={profile.display_name}
          contextType="profile"
          contextId={profile.user_id}
          onClose={() => setShowSafety(false)}
          onBlocked={() => navigate("/discover")}
        />
      )}
    </AppShell>
  );
}
