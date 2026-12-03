import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, Inbox, MapPin, MessageCircle, X } from "lucide-react";
import { AppShell } from "../components/AppShell";
import { Button, Card, SectionHeader } from "../components/ui";
import { api, ApiError, resolveMediaUrl } from "../lib/api";
import type { ConversationsListResponse, IncomingLikeOut, LikeRespondResponse } from "../types/api";

export function IncomingInterestsPage() {
  const queryClient = useQueryClient();
  const navigate = useNavigate();
  const [feedback, setFeedback] = useState<{ text: string; conversationId?: string } | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const { data: incoming = [], isLoading } = useQuery({
    queryKey: ["likes", "incoming"],
    queryFn: () => api.get<IncomingLikeOut[]>("/likes/incoming"),
  });

  const { data: convData } = useQuery({
    queryKey: ["conversations"],
    queryFn: () => api.get<ConversationsListResponse>("/conversations"),
  });

  const slotStatus = convData?.slot_status;
  const isAtThreeChatCap = Boolean(slotStatus?.is_full);

  const respondMut = useMutation({
    mutationFn: ({ likeId, decision }: { likeId: string; decision: "accepted" | "declined" }) =>
      api.post<LikeRespondResponse>(`/likes/${likeId}/respond`, {
        decision,
        start_conversation: true,
      }),
    onSuccess: (res) => {
      queryClient.invalidateQueries({ queryKey: ["likes"] });
      queryClient.invalidateQueries({ queryKey: ["conversations"] });
      queryClient.invalidateQueries({ queryKey: ["matches"] });

      if (res.like.status === "declined") {
        setFeedback({ text: "Note declined thoughtfully." });
        return;
      }
      if (res.conversation) {
        setFeedback({
          text: "It's a match! Conversation opened in Chat.",
          conversationId: res.conversation.id,
        });
      } else if (res.conversation_notice) {
        setFeedback({
          text: res.conversation_notice,
        });
      }
    },
    onError: (err) => setErrorMsg(err instanceof ApiError ? err.message : "Could not process response."),
  });

  return (
    <AppShell>
      <div className="space-y-6">
        <SectionHeader
          eyebrow="Incoming Likes"
          title="People who wrote to you"
          subtitle="Every like responds directly to something on your profile."
        />

        {/* Compact 3-chat notice right on the Likes page (never a bulky banner) */}
        {slotStatus && (
          <p
            className={`text-[14px] px-4 py-2.5 rounded-control border ${
              isAtThreeChatCap
                ? "bg-peach/55 border-terracotta/40 text-ink"
                : "bg-surface border-border text-muted-strong"
            }`}
          >
            {isAtThreeChatCap ? (
              <>
                You are already talking to three people at this moment — you can&apos;t match with more until
                you close one in{" "}
                <Link to="/connect" className="font-medium text-terracotta underline underline-offset-4">
                  Chat
                </Link>
                .
              </>
            ) : (
              <>
                Currently talking to {slotStatus.occupied_slots} of {slotStatus.max_slots} people.
              </>
            )}
          </p>
        )}

        {feedback && (
          <div className="rounded-card bg-sage-soft border border-sage/35 p-4 flex flex-wrap items-center justify-between gap-3 text-sm text-success">
            <span>{feedback.text}</span>
            {feedback.conversationId ? (
              <Button size="sm" variant="sage" onClick={() => navigate(`/connect/${feedback.conversationId}`)}>
                <MessageCircle className="w-4 h-4" />
                Open Chat
              </Button>
            ) : (
              <Link to="/connect" className="text-[13px] font-medium underline underline-offset-4">
                Go to Chat
              </Link>
            )}
          </div>
        )}

        {errorMsg && (
          <div className="rounded-card bg-error/10 border border-error/25 p-4 text-sm text-error">
            {errorMsg}
          </div>
        )}

        {isLoading ? (
          <div className="rounded-card bg-surface border border-border p-8 animate-pulse h-48" />
        ) : incoming.length === 0 ? (
          <Card className="p-10 text-center space-y-3">
            <Inbox className="w-7 h-7 text-muted mx-auto" />
            <h2 className="font-serif text-2xl text-ink">No incoming likes right now</h2>
            <p className="text-[15px] text-muted-strong">
              Browse Discover to send a thoughtful opener to someone interesting.
            </p>
            <div className="pt-2">
              <Link to="/discover">
                <Button size="sm">Explore Discover</Button>
              </Link>
            </div>
          </Card>
        ) : (
          <div className="space-y-5">
            {incoming.map(({ like, sender_profile }) => {
              const avatar = sender_profile.photos[0]?.url;
              return (
                <Card key={like.id} className="space-y-5">
                  <div className="flex flex-wrap items-center justify-between gap-4">
                    <Link to={`/users/${sender_profile.user_id}`} className="flex items-center gap-4 group">
                      {avatar ? (
                        <img
                          src={resolveMediaUrl(avatar)}
                          alt={sender_profile.display_name}
                          className="w-16 h-16 rounded-card object-cover border border-border"
                        />
                      ) : (
                        <div className="w-16 h-16 rounded-card bg-peach/40 flex items-center justify-center font-serif text-2xl">
                          {sender_profile.display_name[0]}
                        </div>
                      )}
                      <div>
                        <h2 className="font-serif text-2xl text-ink group-hover:text-terracotta transition-colors">
                          {sender_profile.display_name}, {sender_profile.age}
                        </h2>
                        <p className="text-[13px] text-muted-strong flex items-center gap-1.5 mt-1">
                          <MapPin className="w-3.5 h-3.5 text-terracotta" />
                          {sender_profile.location}
                          {sender_profile.occupation_or_college
                            ? ` • ${sender_profile.occupation_or_college}`
                            : ""}
                        </p>
                      </div>
                    </Link>

                    <Link
                      to={`/users/${sender_profile.user_id}`}
                      className="text-[13px] font-medium text-muted-strong hover:text-ink underline underline-offset-4"
                    >
                      Read full profile
                    </Link>
                  </div>

                  <div className="rounded-card bg-canvas border border-border p-5 space-y-2">
                    {like.target_preview && (
                      <p className="text-[13px] font-medium text-muted-strong">
                        Replied to {like.target_type}: &ldquo;{like.target_preview}&rdquo;
                      </p>
                    )}
                    <p className="font-serif text-lg sm:text-xl text-ink leading-snug">
                      &ldquo;{like.comment}&rdquo;
                    </p>
                  </div>

                  <div className="flex flex-wrap gap-3 pt-1">
                    <Button
                      variant="secondary"
                      disabled={respondMut.isPending}
                      onClick={() => respondMut.mutate({ likeId: like.id, decision: "declined" })}
                    >
                      <X className="w-4 h-4" />
                      Decline
                    </Button>
                    <Button
                      disabled={respondMut.isPending || isAtThreeChatCap}
                      onClick={() => respondMut.mutate({ likeId: like.id, decision: "accepted" })}
                      title={
                        isAtThreeChatCap
                          ? "You are already talking to three people at this moment"
                          : undefined
                      }
                    >
                      <Check className="w-4 h-4" />
                      {isAtThreeChatCap ? "Talking to 3 people already" : "Accept & Chat"}
                    </Button>
                  </div>
                </Card>
              );
            })}
          </div>
        )}
      </div>
    </AppShell>
  );
}
