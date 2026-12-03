import React, { useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ArrowLeft,
  CalendarHeart,
  Check,
  CheckCheck,
  Flag,
  MapPin,
  PauseCircle,
  PlayCircle,
  Send,
  XCircle,
} from "lucide-react";
import { AppShell } from "../components/AppShell";
import { SafetyModal } from "../components/SafetyModal";
import { Button } from "../components/ui";
import { api, ApiError, buildWsUrl, resolveMediaUrl } from "../lib/api";
import { useAuth } from "../context/AuthContext";
import type { ConversationOut, DatePlanOut, MessageOut } from "../types/api";

export function ChatPage() {
  const { conversationId } = useParams<{ conversationId: string }>();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { user, token } = useAuth();

  const [draft, setDraft] = useState("");
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [showSafety, setShowSafety] = useState(false);
  const bottomRef = useRef<HTMLDivElement | null>(null);

  const { data: conversation, isLoading: convLoading } = useQuery({
    queryKey: ["conversation", conversationId],
    queryFn: () => api.get<ConversationOut>(`/conversations/${conversationId}`),
    enabled: !!conversationId,
  });

  const { data: messages = [] } = useQuery({
    queryKey: ["messages", conversationId],
    queryFn: () => api.get<MessageOut[]>(`/conversations/${conversationId}/messages`),
    enabled: !!conversationId,
    refetchInterval: 8000,
  });

  const { data: datePlans = [] } = useQuery({
    queryKey: ["date-plans", conversationId],
    queryFn: () => api.get<DatePlanOut[]>(`/conversations/${conversationId}/date-plans`),
    enabled: !!conversationId,
  });

  useEffect(() => {
    if (!conversationId || !token) return;
    const ws = new WebSocket(buildWsUrl(conversationId, token));
    const pingTimer = window.setInterval(() => {
      if (ws.readyState === WebSocket.OPEN) {
        ws.send("ping");
      }
    }, 25000);

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        if (data.type === "new_message" || data.type === "messages_read") {
          queryClient.invalidateQueries({ queryKey: ["messages", conversationId] });
          queryClient.invalidateQueries({ queryKey: ["conversations"] });
        } else if (data.type === "conversation_updated") {
          queryClient.invalidateQueries({ queryKey: ["conversation", conversationId] });
          queryClient.invalidateQueries({ queryKey: ["messages", conversationId] });
          queryClient.invalidateQueries({ queryKey: ["conversations"] });
        } else if (data.type === "date_plan_updated") {
          queryClient.invalidateQueries({ queryKey: ["date-plans", conversationId] });
          queryClient.invalidateQueries({ queryKey: ["messages", conversationId] });
        }
      } catch {
        // ignore keepalive parse errors
      }
    };

    return () => {
      window.clearInterval(pingTimer);
      ws.close();
    };
  }, [conversationId, token, queryClient]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages.length]);

  const sendMut = useMutation({
    mutationFn: (content: string) =>
      api.post<MessageOut>(`/conversations/${conversationId}/messages`, { content }),
    onSuccess: () => {
      setDraft("");
      setErrorMsg(null);
      queryClient.invalidateQueries({ queryKey: ["messages", conversationId] });
      queryClient.invalidateQueries({ queryKey: ["conversations"] });
    },
    onError: (err) => setErrorMsg(err instanceof ApiError ? err.message : "Could not send message."),
  });

  const pauseMut = useMutation({
    mutationFn: () =>
      api.post<ConversationOut>(
        `/conversations/${conversationId}/${conversation?.status === "paused" ? "resume" : "pause"}`
      ),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["conversation", conversationId] });
      queryClient.invalidateQueries({ queryKey: ["conversations"] });
      queryClient.invalidateQueries({ queryKey: ["messages", conversationId] });
    },
  });

  const closeMut = useMutation({
    mutationFn: (forceUnmatch: boolean) =>
      api.post<ConversationOut>(`/conversations/${conversationId}/close`, { force_unmatch: forceUnmatch }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["conversation", conversationId] });
      queryClient.invalidateQueries({ queryKey: ["conversations"] });
      queryClient.invalidateQueries({ queryKey: ["messages", conversationId] });
    },
  });

  const handleSend = (e: React.FormEvent) => {
    e.preventDefault();
    if (!draft.trim()) return;
    sendMut.mutate(draft);
  };

  if (convLoading || !conversation) {
    return (
      <AppShell>
        <div className="rounded-card bg-surface border border-border p-8 animate-pulse h-96" />
      </AppShell>
    );
  }

  const other = conversation.other_user;
  const avatar = other.photos[0]?.url;
  const latestPlan = datePlans[0];
  const closeRequestedByOther =
    conversation.close_requested_by && conversation.close_requested_by !== user?.id;
  const closeRequestedByMe =
    conversation.close_requested_by && conversation.close_requested_by === user?.id;

  return (
    <AppShell>
      <div className="flex flex-col h-[calc(100vh-11rem)] md:h-[calc(100vh-6rem)] bg-surface border border-border rounded-card overflow-hidden">
        {/* Header */}
        <div className="px-4 sm:px-6 py-4 border-b border-border bg-surface flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3 min-w-0">
            <Link to="/connect" className="p-2 rounded-control hover:bg-canvas text-muted-strong">
              <ArrowLeft className="w-4 h-4" />
            </Link>
            <Link to={`/users/${other.user_id}`} className="flex items-center gap-3 min-w-0 group">
              {avatar ? (
                <img
                  src={resolveMediaUrl(avatar)}
                  alt={other.display_name}
                  className="w-11 h-11 rounded-control object-cover border border-border"
                />
              ) : (
                <div className="w-11 h-11 rounded-control bg-peach/40 flex items-center justify-center font-serif text-lg">
                  {other.display_name[0]}
                </div>
              )}
              <div className="min-w-0">
                <h1 className="font-serif text-xl text-ink truncate group-hover:text-terracotta transition-colors">
                  {other.display_name}, {other.age}
                </h1>
                <p className="text-xs text-muted-strong flex items-center gap-1.5 truncate">
                  <MapPin className="w-3.5 h-3.5 text-terracotta" />
                  {other.location}
                  {conversation.both_location_consented
                    ? " • Midpoint sharing enabled"
                    : " • Manual area entry for dates"}
                </p>
              </div>
            </Link>
          </div>

          <div className="flex items-center gap-2 flex-wrap">
            {conversation.status !== "closed" && (
              <>
                <Link to={`/connect/${conversation.id}/plan`}>
                  <Button size="sm">
                    <CalendarHeart className="w-4 h-4" />
                    Plan a date
                  </Button>
                </Link>

                <Button
                  variant="secondary"
                  size="sm"
                  onClick={() => pauseMut.mutate()}
                  title="Paused conversations continue to hold one of your 3 intentional slots"
                >
                  {conversation.status === "paused" ? (
                    <>
                      <PlayCircle className="w-4 h-4 text-success" />
                      Resume
                    </>
                  ) : (
                    <>
                      <PauseCircle className="w-4 h-4 text-sage" />
                      Pause
                    </>
                  )}
                </Button>
              </>
            )}

            <button
              type="button"
              onClick={() => setShowSafety(true)}
              className="p-2.5 rounded-control border border-border bg-surface hover:bg-error/10 text-muted-strong hover:text-error transition-colors"
              title="Report or Block"
            >
              <Flag className="w-4 h-4" />
            </button>
          </div>
        </div>

        {/* Status / Mutual Close / Active Plan Banners */}
        {conversation.status === "paused" && (
          <div className="px-5 py-3 bg-sage-soft border-b border-sage/30 text-[13px] text-ink flex items-center justify-between gap-3">
            <span>
              This conversation is <strong>paused</strong>. Paused conversations continue to hold 1 of your 3
              intentional slots.
            </span>
            <button onClick={() => pauseMut.mutate()} className="font-medium text-success underline">
              Resume
            </button>
          </div>
        )}

        {conversation.status !== "closed" && closeRequestedByOther && (
          <div className="px-5 py-3 bg-peach/55 border-b border-terracotta/35 text-[13px] text-ink flex flex-wrap items-center justify-between gap-3">
            <span>
              <strong>{other.display_name}</strong> proposed mutually closing this conversation to release both slots.
            </span>
            <Button size="sm" onClick={() => closeMut.mutate(false)}>
              Confirm Mutual Close
            </Button>
          </div>
        )}

        {conversation.status !== "closed" && closeRequestedByMe && (
          <div className="px-5 py-3 bg-canvas border-b border-border text-[13px] text-muted-strong flex flex-wrap items-center justify-between gap-2">
            <span>You proposed wrapping up mutually. Waiting for {other.display_name} to confirm.</span>
            <button
              onClick={() => closeMut.mutate(true)}
              className="text-xs underline hover:text-ink"
            >
              Close & release slot immediately
            </button>
          </div>
        )}

        {latestPlan && (
          <Link
            to={`/connect/${conversation.id}/plan`}
            className="px-5 py-3 bg-sage-soft/80 border-b border-sage/25 flex items-center justify-between gap-3 text-[13px] hover:bg-sage-soft transition-colors"
          >
            <span className="text-ink truncate">
              Date itinerary v{latestPlan.version}: <strong>{latestPlan.itinerary.title}</strong> (₹
              {latestPlan.itinerary.total_estimated_cost_inr})
            </span>
            <span className="px-2.5 py-0.5 rounded-control bg-surface border border-sage/30 text-success text-xs font-medium capitalize shrink-0">
              {latestPlan.status.replace("_", " ")}
            </span>
          </Link>
        )}

        {/* Messages */}
        <div className="flex-1 overflow-y-auto px-4 sm:px-6 py-5 space-y-4 bg-canvas/55">
          {messages.map((msg) => {
            if (msg.message_type === "system" || msg.message_type === "date_plan_card") {
              return (
                <div key={msg.id} className="flex justify-center">
                  <div
                    className={`max-w-lg rounded-card px-4 py-3 text-[13px] text-center border ${
                      msg.message_type === "date_plan_card"
                        ? "bg-sage-soft border-sage/30 text-ink font-medium"
                        : "bg-surface border-border text-muted-strong"
                    }`}
                  >
                    <p>{msg.content}</p>
                    {msg.message_type === "date_plan_card" && (
                      <Link
                        to={`/connect/${conversation.id}/plan`}
                        className="inline-block mt-1.5 text-success underline underline-offset-4 font-medium"
                      >
                        Open local guide itinerary →
                      </Link>
                    )}
                  </div>
                </div>
              );
            }

            const isMine = msg.sender_id === user?.id;
            const timeStr = new Date(msg.created_at).toLocaleTimeString([], {
              hour: "2-digit",
              minute: "2-digit",
            });

            return (
              <div key={msg.id} className={`flex ${isMine ? "justify-end" : "justify-start"}`}>
                <div
                  className={`max-w-[80%] sm:max-w-md rounded-card px-4 py-3 text-[15px] leading-relaxed ${
                    isMine
                      ? "bg-terracotta text-surface"
                      : "bg-surface border border-border text-ink"
                  }`}
                >
                  <p className="whitespace-pre-wrap">{msg.content}</p>
                  <div
                    className={`mt-1.5 flex items-center justify-end gap-1 text-[11px] ${
                      isMine ? "text-surface/85" : "text-muted"
                    }`}
                  >
                    <span>{timeStr}</span>
                    {isMine &&
                      (msg.read_at ? (
                        <CheckCheck className="w-3.5 h-3.5" aria-label="Read" />
                      ) : (
                        <Check className="w-3.5 h-3.5" aria-label="Sent" />
                      ))}
                  </div>
                </div>
              </div>
            );
          })}
          <div ref={bottomRef} />
        </div>

        {/* Footer Composer */}
        {errorMsg && <div className="px-4 py-2 bg-error/10 text-xs text-error">{errorMsg}</div>}

        {conversation.status === "closed" ? (
          <div className="p-4 border-t border-border bg-canvas text-center text-[13px] text-muted-strong">
            This conversation is closed and no longer occupies an intentional slot.
          </div>
        ) : (
          <div className="p-4 border-t border-border bg-surface space-y-2.5">
            <form onSubmit={handleSend} className="flex items-center gap-2.5">
              <input
                type="text"
                disabled={conversation.status === "paused" || sendMut.isPending}
                value={draft}
                onChange={(e) => setDraft(e.target.value)}
                placeholder={
                  conversation.status === "paused"
                    ? "Conversation paused — resume to write..."
                    : `Write a thoughtful message to ${other.display_name}...`
                }
                className="flex-1 rounded-control border border-border bg-canvas px-4 py-2.5 text-[15px] text-ink placeholder:text-muted focus:outline-none disabled:opacity-60"
              />
              <Button
                type="submit"
                disabled={conversation.status === "paused" || sendMut.isPending || !draft.trim()}
                aria-label="Send message"
              >
                <Send className="w-4 h-4" />
              </Button>
            </form>

            {!conversation.close_requested_by && (
              <div className="flex items-center justify-between text-xs text-muted-strong px-0.5">
                <span>Ready to meet offline? Use Plan a date above.</span>
                <button
                  type="button"
                  onClick={() => closeMut.mutate(false)}
                  className="inline-flex items-center gap-1 hover:text-terracotta transition-colors"
                >
                  <XCircle className="w-3.5 h-3.5" />
                  Propose mutual close
                </button>
              </div>
            )}
          </div>
        )}
      </div>

      {showSafety && (
        <SafetyModal
          targetUserId={other.user_id}
          targetName={other.display_name}
          contextType="conversation"
          contextId={conversation.id}
          onClose={() => setShowSafety(false)}
          onBlocked={() => navigate("/connect")}
        />
      )}
    </AppShell>
  );
}
