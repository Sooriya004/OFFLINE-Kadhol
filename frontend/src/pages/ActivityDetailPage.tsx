import React, { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, Calendar, Check, Flag, MapPin, Users, X } from "lucide-react";
import { AppShell } from "../components/AppShell";
import { SafetyModal } from "../components/SafetyModal";
import { Button, Card, Tag } from "../components/ui";
import { ACTIVITY_TYPE_LABELS, api, ApiError, resolveMediaUrl } from "../lib/api";
import { useAuth } from "../context/AuthContext";
import type { ActivityPostOut } from "../types/api";

export function ActivityDetailPage() {
  const { postId } = useParams<{ postId: string }>();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { user } = useAuth();

  const [introNote, setIntroNote] = useState("");
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [showSafety, setShowSafety] = useState(false);

  const { data: post, isLoading } = useQuery({
    queryKey: ["friends", "activity", postId],
    queryFn: () => api.get<ActivityPostOut>(`/friends/activities/${postId}`),
    enabled: !!postId,
  });

  const joinMut = useMutation({
    mutationFn: () => api.post<ActivityPostOut>(`/friends/activities/${postId}/join`, { intro_note: introNote }),
    onSuccess: () => {
      setErrorMsg(null);
      setIntroNote("");
      queryClient.invalidateQueries({ queryKey: ["friends"] });
    },
    onError: (err) => setErrorMsg(err instanceof ApiError ? err.message : "Could not send request."),
  });

  const leaveMut = useMutation({
    mutationFn: () => api.post<ActivityPostOut>(`/friends/activities/${postId}/leave`),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["friends"] }),
    onError: (err) => setErrorMsg(err instanceof ApiError ? err.message : "Could not leave activity."),
  });

  const decideMut = useMutation({
    mutationFn: ({ participantId, decision }: { participantId: string; decision: "accepted" | "rejected" }) =>
      api.post<ActivityPostOut>(`/friends/activities/${postId}/participants/${participantId}/decide`, {
        decision,
      }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["friends"] }),
    onError: (err) => setErrorMsg(err instanceof ApiError ? err.message : "Could not update participant."),
  });

  const cancelMut = useMutation({
    mutationFn: () => api.del(`/friends/activities/${postId}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["friends"] });
      navigate("/friends");
    },
  });

  if (isLoading || !post) {
    return (
      <AppShell>
        <div className="rounded-card bg-surface border border-border p-8 animate-pulse h-80" />
      </AppShell>
    );
  }

  const isCreator = post.creator.user_id === user?.id;
  const eventDate = new Date(post.event_time);
  const pendingRequests = post.participants.filter((p) => p.status === "pending");
  const acceptedPeople = post.participants.filter((p) => p.status === "accepted");

  const handleJoin = (e: React.FormEvent) => {
    e.preventDefault();
    joinMut.mutate();
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex items-center justify-between">
          <Link to="/friends" className="inline-flex items-center gap-1.5 text-[13px] font-medium text-muted-strong hover:text-ink">
            <ArrowLeft className="w-4 h-4" />
            Back to activity board
          </Link>

          {!isCreator && (
            <button
              onClick={() => setShowSafety(true)}
              className="inline-flex items-center gap-1.5 text-[13px] font-medium text-muted-strong hover:text-error"
            >
              <Flag className="w-3.5 h-3.5" />
              Report host
            </button>
          )}
        </div>

        <Card className="p-6 sm:p-8 space-y-6">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div className="space-y-3">
              <div className="flex items-center gap-2 flex-wrap">
                <Tag tone="sage">
                  {ACTIVITY_TYPE_LABELS[post.activity_type] || post.activity_type}
                </Tag>
                <Tag>
                  {post.format_preference === "one_to_one" ? "1-on-1 Buddy" : "Group Meetup"}
                </Tag>
                <Tag tone={post.status === "open" ? "success" : "default"}>
                  <span className="capitalize">{post.status}</span>
                </Tag>
              </div>
              <h1 className="font-serif text-3xl sm:text-4xl text-ink">{post.title}</h1>
            </div>

            <div className="rounded-card bg-canvas border border-border px-4 py-3 text-right">
              <div className="text-xs font-medium text-muted-strong">Spots filled</div>
              <div className="font-serif text-2xl text-ink flex items-center justify-end gap-1.5 mt-0.5">
                <Users className="w-4 h-4 text-sage" />
                {post.current_participants_count} / {post.max_participants}
              </div>
            </div>
          </div>

          <div className="flex flex-wrap gap-5 text-sm text-muted-strong">
            <span className="inline-flex items-center gap-1.5">
              <MapPin className="w-4 h-4 text-sage" />
              {post.location}
            </span>
            <span className="inline-flex items-center gap-1.5">
              <Calendar className="w-4 h-4 text-sage" />
              {eventDate.toLocaleString([], {
                weekday: "short",
                month: "short",
                day: "numeric",
                hour: "2-digit",
                minute: "2-digit",
              })}
            </span>
          </div>

          <p className="text-base text-ink/90 leading-[1.65]">{post.description}</p>

          {/* Host Card */}
          <div className="rounded-card bg-canvas border border-border p-4 flex items-center justify-between gap-3">
            <div className="flex items-center gap-3.5">
              {post.creator.avatar_url ? (
                <img
                  src={resolveMediaUrl(post.creator.avatar_url)}
                  alt={post.creator.display_name}
                  className="w-12 h-12 rounded-control object-cover border border-border"
                />
              ) : (
                <div className="w-12 h-12 rounded-control bg-sage-soft flex items-center justify-center font-serif text-lg">
                  {post.creator.display_name[0]}
                </div>
              )}
              <div>
                <div className="text-sm font-semibold text-ink">
                  Hosted by {post.creator.display_name}, {post.creator.age}
                </div>
                <div className="text-[13px] text-muted-strong">
                  {post.creator.location}
                  {post.creator.occupation_or_college ? ` • ${post.creator.occupation_or_college}` : ""}
                </div>
              </div>
            </div>

            {isCreator && post.status !== "cancelled" && (
              <button
                onClick={() => cancelMut.mutate()}
                className="text-[13px] font-medium text-error hover:underline"
              >
                Cancel activity
              </button>
            )}
          </div>

          {errorMsg && (
            <div className="text-[13px] text-error bg-error/10 border border-error/25 rounded-control p-3">
              {errorMsg}
            </div>
          )}

          {!isCreator && (
            <div>
              {post.my_participation_status === "accepted" || post.my_participation_status === "pending" ? (
                <div className="rounded-card bg-sage-soft border border-sage/35 p-4 flex flex-wrap items-center justify-between gap-3">
                  <span className="text-sm text-success font-medium">
                    {post.my_participation_status === "accepted"
                      ? "You're confirmed for this activity!"
                      : "Your request is waiting for the host's confirmation."}
                  </span>
                  <Button
                    variant="secondary"
                    size="sm"
                    onClick={() => leaveMut.mutate()}
                    disabled={leaveMut.isPending}
                  >
                    Leave Activity
                  </Button>
                </div>
              ) : post.status === "open" ? (
                <form onSubmit={handleJoin} className="space-y-3 rounded-card bg-canvas border border-border p-4">
                  <label className="block text-[13px] font-medium text-ink">
                    Send a brief note to join (never touches dating conversation slots)
                  </label>
                  <div className="flex flex-wrap gap-2.5">
                    <input
                      type="text"
                      value={introNote}
                      onChange={(e) => setIntroNote(e.target.value)}
                      placeholder="e.g. Been playing doubles for a year, would love to join!"
                      className="flex-1 min-w-[220px] rounded-control border border-border bg-surface px-3.5 py-2.5 text-sm text-ink"
                    />
                    <Button type="submit" variant="sage" disabled={joinMut.isPending}>
                      {joinMut.isPending ? "Requesting..." : "Request to Join"}
                    </Button>
                  </div>
                </form>
              ) : (
                <div className="rounded-card bg-canvas border border-border p-4 text-[13px] text-muted-strong">
                  This activity is currently {post.status}.
                </div>
              )}
            </div>
          )}

          {/* Host Pending Requests */}
          {isCreator && pendingRequests.length > 0 && (
            <div className="space-y-3 pt-4 border-t border-border">
              <h2 className="font-serif text-xl text-ink">Pending requests ({pendingRequests.length})</h2>
              {pendingRequests.map((req) => (
                <div
                  key={req.id}
                  className="rounded-card bg-canvas border border-border p-4 flex flex-wrap items-center justify-between gap-3"
                >
                  <div>
                    <div className="text-sm font-medium text-ink">
                      {req.display_name} • <span className="text-muted-strong font-normal">{req.location}</span>
                    </div>
                    {req.intro_note && (
                      <p className="text-[13px] text-muted-strong mt-1 italic">&ldquo;{req.intro_note}&rdquo;</p>
                    )}
                  </div>
                  <div className="flex gap-2">
                    <Button
                      variant="secondary"
                      size="sm"
                      onClick={() => decideMut.mutate({ participantId: req.id, decision: "rejected" })}
                    >
                      <X className="w-3.5 h-3.5" />
                      Decline
                    </Button>
                    <Button
                      variant="sage"
                      size="sm"
                      onClick={() => decideMut.mutate({ participantId: req.id, decision: "accepted" })}
                    >
                      <Check className="w-3.5 h-3.5" />
                      Accept
                    </Button>
                  </div>
                </div>
              ))}
            </div>
          )}

          {/* Accepted Participants */}
          <div className="space-y-3 pt-4 border-t border-border">
            <h2 className="font-serif text-lg text-ink">
              Confirmed participants ({1 + acceptedPeople.length})
            </h2>
            <div className="flex flex-wrap gap-2">
              <Tag tone="sage">{post.creator.display_name} (Host)</Tag>
              {acceptedPeople.map((p) => (
                <Tag key={p.id}>
                  {p.display_name} • {p.location}
                </Tag>
              ))}
            </div>
          </div>
        </Card>
      </div>

      {showSafety && (
        <SafetyModal
          targetUserId={post.creator.user_id}
          targetName={post.creator.display_name}
          contextType="activity"
          contextId={post.id}
          onClose={() => setShowSafety(false)}
          onBlocked={() => navigate("/friends")}
        />
      )}
    </AppShell>
  );
}
