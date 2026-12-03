import { useState } from "react";
import { Link } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Briefcase, Feather, HeartHandshake, MapPin, MessageSquarePlus, Sparkles } from "lucide-react";
import { AppShell } from "../components/AppShell";
import { HingeVitalsStrip } from "../components/HingeVitalsStrip";
import { LikeComposerModal } from "../components/LikeComposerModal";
import { Button, Card, EditorialGallery, PromptCard, SectionHeader, Tag } from "../components/ui";
import { api, INTENTION_LABELS } from "../lib/api";
import type { DailyNoteQuotaOut, ProfilePublicOut } from "../types/api";

export function DiscoverPage() {
  const queryClient = useQueryClient();
  const [intentionFilter, setIntentionFilter] = useState<string>("");
  const [activeNoteTarget, setActiveNoteTarget] = useState<{
    receiverId: string;
    receiverName: string;
    targetType: "prompt" | "photo" | "profile";
    targetId?: string;
    targetPreview: string;
  } | null>(null);
  const [sentBanner, setSentBanner] = useState<string | null>(null);

  const { data: profiles = [], isLoading, error } = useQuery({
    queryKey: ["discovery", intentionFilter],
    queryFn: () =>
      api.get<ProfilePublicOut[]>(
        `/discovery${intentionFilter ? `?intention=${encodeURIComponent(intentionFilter)}` : ""}`
      ),
  });

  const { data: quota } = useQuery({
    queryKey: ["likes", "quota"],
    queryFn: () => api.get<DailyNoteQuotaOut>("/likes/quota"),
    staleTime: 10_000,
  });

  return (
    <AppShell>
      <div className="space-y-8">
        <SectionHeader
          eyebrow="Discover"
          title="People worth meeting offline"
          subtitle="Read someone's story and begin with a thoughtful note on what caught your eye."
          action={
            <div className="flex flex-wrap items-center gap-2.5">
              {quota && (
                <div
                  className={`inline-flex items-center gap-1.5 rounded-control border px-3 py-2 text-[13px] font-medium ${
                    quota.remaining_today === 0
                      ? "bg-error/10 border-error/25 text-error"
                      : "bg-peach/45 border-terracotta/25 text-ink"
                  }`}
                  title={quota.resets_note}
                >
                  <Feather className="w-3.5 h-3.5 text-terracotta" />
                  <span>
                    {quota.remaining_today} of {quota.daily_limit} notes left today
                  </span>
                </div>
              )}

              <select
                value={intentionFilter}
                onChange={(e) => setIntentionFilter(e.target.value)}
                className="rounded-control border border-border bg-surface px-3.5 py-2 text-[13px] font-medium text-ink"
                aria-label="Filter by relationship intention"
              >
                <option value="">All intentions</option>
                {Object.entries(INTENTION_LABELS).map(([k, v]) => (
                  <option key={k} value={k}>
                    {v}
                  </option>
                ))}
              </select>
            </div>
          }
        />

        {sentBanner && (
          <div className="rounded-card bg-sage-soft border border-sage/35 px-4 py-3 text-sm text-success flex items-center justify-between gap-4">
            <span>{sentBanner}</span>
            <button
              onClick={() => setSentBanner(null)}
              className="text-[13px] font-medium underline underline-offset-4"
            >
              Dismiss
            </button>
          </div>
        )}

        {isLoading ? (
          <div className="space-y-8">
            {[1, 2].map((n) => (
              <div key={n} className="rounded-card bg-surface border border-border p-8 animate-pulse h-96" />
            ))}
          </div>
        ) : error ? (
          <Card className="p-8 text-center text-sm text-error">
            Could not load discovery feed right now.
          </Card>
        ) : profiles.length === 0 ? (
          <Card className="p-10 text-center space-y-4">
            <Sparkles className="w-7 h-7 text-terracotta mx-auto" />
            <h2 className="font-serif text-2xl text-ink">You&apos;re caught up for today</h2>
            <p className="text-[15px] text-muted-strong max-w-md mx-auto leading-relaxed">
              OFFLINE keeps discovery unhurried. Check your incoming likes, continue a chat, or join a
              weekend community activity in Friends.
            </p>
            <div className="flex flex-wrap justify-center gap-3 pt-2">
              <Link to="/interests">
                <Button size="sm">View Likes</Button>
              </Link>
              <Link to="/friends">
                <Button size="sm" variant="secondary">
                  Explore Friends
                </Button>
              </Link>
            </div>
          </Card>
        ) : (
          <div className="space-y-10">
            {profiles.map((person) => (
              <article
                key={person.user_id}
                className="rounded-card bg-surface border border-border p-5 sm:p-8 shadow-subtle transition-shadow duration-200 ease-editorial hover:shadow-sheet"
              >
                <div className="grid lg:grid-cols-12 gap-8 items-start">
                  <div className="lg:col-span-5">
                    <EditorialGallery
                      photos={person.photos}
                      personName={person.display_name}
                      layout="split"
                      onCommentPhoto={(photo) =>
                        setActiveNoteTarget({
                          receiverId: person.user_id,
                          receiverName: person.display_name,
                          targetType: "photo",
                          targetId: photo.id,
                          targetPreview: photo.caption || `${person.display_name}'s photo`,
                        })
                      }
                    />
                  </div>

                  <div className="lg:col-span-7 flex flex-col justify-between space-y-7">
                    <div className="space-y-4">
                      <div className="flex flex-wrap items-start justify-between gap-3">
                        <div>
                          <Link
                            to={`/users/${person.user_id}`}
                            className="font-serif text-3xl sm:text-[34px] leading-tight text-ink hover:text-terracotta transition-colors"
                          >
                            {person.display_name}, {person.age}
                          </Link>
                          <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-[13px] text-muted-strong mt-1.5">
                            <span className="inline-flex items-center gap-1.5">
                              <MapPin className="w-3.5 h-3.5 text-terracotta" />
                              {person.location}
                              {person.approximate_distance_km != null
                                ? ` (~${person.approximate_distance_km} km away)`
                                : ""}
                            </span>
                            {person.occupation_or_college && (
                              <span className="inline-flex items-center gap-1.5">
                                <Briefcase className="w-3.5 h-3.5 text-muted" />
                                {person.occupation_or_college}
                              </span>
                            )}
                          </div>
                        </div>

                        <Tag tone="peach">
                          <HeartHandshake className="w-3.5 h-3.5 text-terracotta" />
                          {INTENTION_LABELS[person.relationship_intention] || person.relationship_intention}
                        </Tag>
                      </div>

                      <p className="text-[15px] sm:text-base text-ink/90 leading-[1.65] pt-1">
                        {person.bio}
                      </p>

                      {person.compatibility_reasons && person.compatibility_reasons.length > 0 && (
                        <div className="flex flex-wrap gap-1.5">
                          {person.compatibility_reasons.map((reason) => (
                            <Tag key={reason} tone="sage">
                              <Sparkles className="w-3 h-3 text-sage" />
                              {reason}
                            </Tag>
                          ))}
                        </div>
                      )}

                      <HingeVitalsStrip profile={person} />
                    </div>

                    {person.prompts.length > 0 && (
                      <div className="space-y-4">
                        {person.prompts.map((prompt) => (
                          <PromptCard
                            key={prompt.id}
                            question={prompt.question}
                            answer={prompt.answer}
                            actionLabel="Reply to this prompt"
                            onComment={() =>
                              setActiveNoteTarget({
                                receiverId: person.user_id,
                                receiverName: person.display_name,
                                targetType: "prompt",
                                targetId: prompt.id,
                                targetPreview: prompt.question,
                              })
                            }
                          />
                        ))}
                      </div>
                    )}

                    {person.interests.length > 0 && (
                      <div className="space-y-2.5">
                        <p className="text-[13px] font-medium text-muted-strong">Shared interests &amp; curiosities</p>
                        <div className="flex flex-wrap gap-2">
                          {person.interests.map((interest) => (
                            <Tag key={interest.id}>{interest.name}</Tag>
                          ))}
                        </div>
                      </div>
                    )}

                    <div className="pt-5 border-t border-border flex flex-wrap items-center justify-between gap-3">
                      <Link
                        to={`/users/${person.user_id}`}
                        className="text-[14px] font-medium text-muted-strong hover:text-ink underline underline-offset-4 transition-colors"
                      >
                        Read full profile
                      </Link>

                      <Button
                        size="md"
                        onClick={() =>
                          setActiveNoteTarget({
                            receiverId: person.user_id,
                            receiverName: person.display_name,
                            targetType: "profile",
                            targetPreview: `${person.display_name} in ${person.location}`,
                          })
                        }
                      >
                        <MessageSquarePlus className="w-4 h-4" />
                        Write a Note
                      </Button>
                    </div>
                  </div>
                </div>
              </article>
            ))}
          </div>
        )}
      </div>

      {activeNoteTarget && (
        <LikeComposerModal
          receiverId={activeNoteTarget.receiverId}
          receiverName={activeNoteTarget.receiverName}
          targetType={activeNoteTarget.targetType}
          targetId={activeNoteTarget.targetId}
          targetPreview={activeNoteTarget.targetPreview}
          onClose={() => setActiveNoteTarget(null)}
          onSuccess={() => {
            const name = activeNoteTarget.receiverName;
            setActiveNoteTarget(null);
            setSentBanner(`Your note was sent to ${name}. You'll connect if they accept.`);
            queryClient.invalidateQueries({ queryKey: ["likes", "quota"] });
            queryClient.invalidateQueries({ queryKey: ["discovery"] });
          }}
        />
      )}
    </AppShell>
  );
}
