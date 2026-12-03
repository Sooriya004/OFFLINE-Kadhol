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
  MessageCircle,
  PauseCircle,
  PlayCircle,
  Send,
  XCircle,
} from "lucide-react";
import { AppShell } from "../components/AppShell";
import { DatePlannerPanel } from "../components/DatePlannerPanel";
import { SafetyModal } from "../components/SafetyModal";
import { Button, Card, Tag } from "../components/ui";
import { api, ApiError, buildWsUrl, resolveMediaUrl } from "../lib/api";
import { useAuth } from "../context/AuthContext";
import type { ConversationOut, ConversationsListResponse, DatePlanOut, MessageOut } from "../types/api";

export function ConnectPage({ initialPlannerOpen = false }: { initialPlannerOpen?: boolean }) {
  const { conversationId } = useParams<{ conversationId?: string }>();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { user, token } = useAuth();

  const [showPlanner, setShowPlanner] = useState(initialPlannerOpen);
  const [showClosed, setShowClosed] = useState(false);
  const [draft, setDraft] = useState("");
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [showSafety, setShowSafety] = useState(false);
  const bottomRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    setShowPlanner(initialPlannerOpen);
  }, [initialPlannerOpen, conversationId]);

  const { data: listData, isLoading: listLoading } = useQuery({
    queryKey: ["conversations"],
    queryFn: () => api.get<ConversationsListResponse>("/conversations"),
  });

  const activeOrPaused = (listData?.conversations || []).filter((c) => c.status !== "closed");
  const closedConvs = (listData?.conversations || []).filter((c) => c.status === "closed");
  const readyMatches = listData?.ready_matches || [];

  const activeConvId = conversationId || activeOrPaused[0]?.id;

  const { data: conversation } = useQuery({
    queryKey: ["conversation", activeConvId],
    queryFn: () => api.get<ConversationOut>(`/conversations/${activeConvId}`),
    enabled: !!activeConvId,
  });

  const { data: messages = [] } = useQuery({
    queryKey: ["messages", activeConvId],
    queryFn: () => api.get<MessageOut[]>(`/conversations/${activeConvId}/messages`),
    enabled: !!activeConvId && !showPlanner,
    refetchInterval: 8000,
  });

  const { data: datePlans = [] } = useQuery({
    queryKey: ["date-plans", activeConvId],
    queryFn: () => api.get<DatePlanOut[]>(`/conversations/${activeConvId}/date-plans`),
    enabled: !!activeConvId,
  });

  useEffect(() => {
    if (!activeConvId || !token) return;
    const ws = new WebSocket(buildWsUrl(activeConvId, token));
    const pingTimer = window.setInterval(() => {
      if (ws.readyState === WebSocket.OPEN) ws.send("ping");
    }, 25000);

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        if (data.type === "new_message" || data.type === "messages_read") {
          queryClient.invalidateQueries({ queryKey: ["messages", activeConvId] });
          queryClient.invalidateQueries({ queryKey: ["conversations"] });
        } else if (data.type === "conversation_updated") {
          queryClient.invalidateQueries({ queryKey: ["conversation", activeConvId] });
          queryClient.invalidateQueries({ queryKey: ["messages", activeConvId] });
          queryClient.invalidateQueries({ queryKey: ["conversations"] });
        } else if (data.type === "date_plan_updated") {
          queryClient.invalidateQueries({ queryKey: ["date-plans", activeConvId] });
          queryClient.invalidateQueries({ queryKey: ["messages", activeConvId] });
        }
      } catch {
        // ignore keepalive parse errors
      }
    };

    return () => {
      window.clearInterval(pingTimer);
      ws.close();
    };
  }, [activeConvId, token, queryClient]);

  useEffect(() => {
    if (!showPlanner) {
      bottomRef.current?.scrollIntoView({ behavior: "smooth" });
    }
  }, [messages.length, showPlanner]);

  const startConvMut = useMutation({
    mutationFn: (matchId: string) => api.post<ConversationOut>("/conversations", { match_id: matchId }),
    onSuccess: (conv) => {
      setErrorMsg(null);
      queryClient.invalidateQueries({ queryKey: ["conversations"] });
      navigate(`/connect/${conv.id}`);
    },
    onError: (err) => setErrorMsg(err instanceof ApiError ? err.message : "Could not open chat."),
  });

  const sendMut = useMutation({
    mutationFn: (content: string) =>
      api.post<MessageOut>(`/conversations/${activeConvId}/messages`, { content }),
    onSuccess: () => {
      setDraft("");
      setErrorMsg(null);
      queryClient.invalidateQueries({ queryKey: ["messages", activeConvId] });
      queryClient.invalidateQueries({ queryKey: ["conversations"] });
    },
    onError: (err) => setErrorMsg(err instanceof ApiError ? err.message : "Could not send message."),
  });

  const pauseMut = useMutation({
    mutationFn: () =>
      api.post<ConversationOut>(
        `/conversations/${activeConvId}/${conversation?.status === "paused" ? "resume" : "pause"}`
      ),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["conversation", activeConvId] });
      queryClient.invalidateQueries({ queryKey: ["conversations"] });
      queryClient.invalidateQueries({ queryKey: ["messages", activeConvId] });
    },
  });

  const closeMut = useMutation({
    mutationFn: (forceUnmatch: boolean) =>
      api.post<ConversationOut>(`/conversations/${activeConvId}/close`, { force_unmatch: forceUnmatch }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["conversation", activeConvId] });
      queryClient.invalidateQueries({ queryKey: ["conversations"] });
      queryClient.invalidateQueries({ queryKey: ["messages", activeConvId] });
    },
  });

  const handleSend = (e: React.FormEvent) => {
    e.preventDefault();
    if (!draft.trim()) return;
    sendMut.mutate(draft);
  };

  const other = conversation?.other_user;
  const latestPlan = datePlans[0];
  const closeRequestedByOther =
    conversation?.close_requested_by && conversation.close_requested_by !== user?.id;
  const closeRequestedByMe =
    conversation?.close_requested_by && conversation.close_requested_by === user?.id;

  return (
    <AppShell>
      <div className="h-[calc(100vh-10rem)] md:h-[calc(100vh-5rem)] bg-surface border border-border rounded-card overflow-hidden grid md:grid-cols-12">
        {/* Left Pane: Conversation List (hidden on mobile when a specific chat is open) */}
        <div
          className={`md:col-span-4 border-r border-border flex flex-col bg-surface overflow-hidden ${
            conversationId ? "hidden md:flex" : "flex"
          }`}
        >
          <div className="px-5 py-4 border-b border-border flex items-center justify-between">
            <div>
              <h1 className="font-serif text-2xl text-ink">Chat</h1>
              {listData?.slot_status && (
                <p className="text-xs text-muted-strong mt-0.5">
                  {listData.slot_status.occupied_slots} of {listData.slot_status.max_slots} active
                </p>
              )}
            </div>
            {closedConvs.length > 0 && (
              <button
                type="button"
                onClick={() => setShowClosed((v) => !v)}
                className="text-xs font-medium text-muted-strong hover:text-ink underline underline-offset-4"
              >
                {showClosed ? "Active" : `Closed (${closedConvs.length})`}
              </button>
            )}
          </div>

          <div className="flex-1 overflow-y-auto divide-y divide-border/70">
            {listLoading ? (
              <div className="p-5 text-sm text-muted-strong">Loading chats...</div>
            ) : showClosed ? (
              closedConvs.map((c) => (
                <Link
                  key={c.id}
                  to={`/connect/${c.id}`}
                  onClick={() => setShowPlanner(false)}
                  className={`block px-5 py-4 hover:bg-canvas transition-colors ${
                    c.id === activeConvId ? "bg-canvas" : ""
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <span className="font-serif text-lg text-ink">{c.other_user.display_name}</span>
                    <span className="text-xs text-muted">Closed</span>
                  </div>
                  <p className="text-[13px] text-muted truncate mt-1">{c.last_message?.content}</p>
                </Link>
              ))
            ) : activeOrPaused.length === 0 && readyMatches.length === 0 ? (
              <div className="p-8 text-center space-y-3">
                <MessageCircle className="w-6 h-6 text-muted mx-auto" />
                <p className="font-serif text-lg text-ink">No conversations yet</p>
                <p className="text-[13px] text-muted-strong">
                  Accept an incoming note on Likes to start chatting.
                </p>
                <Link to="/interests" className="inline-block">
                  <Button size="sm">View Likes</Button>
                </Link>
              </div>
            ) : (
              <>
                {activeOrPaused.map((c) => {
                  const avatar = c.other_user.photos[0]?.url;
                  const selected = c.id === activeConvId;
                  return (
                    <Link
                      key={c.id}
                      to={`/connect/${c.id}`}
                      onClick={() => setShowPlanner(false)}
                      className={`flex items-center gap-3.5 px-4 py-3.5 transition-colors ${
                        selected ? "bg-peach/35" : "hover:bg-canvas"
                      }`}
                    >
                      {avatar ? (
                        <img
                          src={resolveMediaUrl(avatar)}
                          alt={c.other_user.display_name}
                          className="w-12 h-12 rounded-card object-cover border border-border shrink-0"
                        />
                      ) : (
                        <div className="w-12 h-12 rounded-card bg-peach/40 flex items-center justify-center font-serif text-lg shrink-0">
                          {c.other_user.display_name[0]}
                        </div>
                      )}
                      <div className="min-w-0 flex-1">
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-serif text-[17px] text-ink truncate">
                            {c.other_user.display_name}
                          </span>
                          {c.unread_count > 0 && (
                            <span className="px-2 py-0.5 rounded-control bg-terracotta text-surface text-[11px] font-semibold">
                              {c.unread_count}
                            </span>
                          )}
                        </div>
                        <p className="text-xs text-muted-strong truncate mt-0.5">
                          {c.status === "paused"
                            ? "Paused"
                            : c.last_message?.content || c.origin_comment || c.other_user.location}
                        </p>
                      </div>
                    </Link>
                  );
                })}

                {/* Compact list of matched profiles ready to start if any */}
                {readyMatches.length > 0 && (
                  <div className="px-4 py-3 bg-canvas/50 space-y-2">
                    <p className="text-xs font-medium text-muted-strong">Ready matches</p>
                    {readyMatches.map((m) => (
                      <div key={m.id} className="flex items-center justify-between gap-2">
                        <span className="text-[13px] font-medium text-ink truncate">
                          {m.other_user.display_name}
                        </span>
                        <Button
                          size="sm"
                          variant="secondary"
                          disabled={startConvMut.isPending}
                          onClick={() => startConvMut.mutate(m.id)}
                          className="px-2.5 py-1 text-xs"
                        >
                          Start chat
                        </Button>
                      </div>
                    ))}
                  </div>
                )}
              </>
            )}
          </div>
        </div>

        {/* Right Pane: Active Chat + Embedded AI Date Planner Toggle */}
        <div
          className={`md:col-span-8 flex flex-col overflow-hidden ${
            !conversationId ? "hidden md:flex" : "flex"
          }`}
        >
          {!conversation || !other ? (
            <div className="flex-1 flex items-center justify-center p-8 text-center">
              <Card className="max-w-sm p-8 space-y-3 border-border">
                <MessageCircle className="w-7 h-7 text-terracotta mx-auto" />
                <h2 className="font-serif text-2xl text-ink">Select a conversation</h2>
                <p className="text-sm text-muted-strong">
                  Choose someone from the left to chat or plan a date together.
                </p>
              </Card>
            </div>
          ) : (
            <>
              {/* Chat Header with prominent "Plan a date" button on top */}
              <div className="px-4 sm:px-6 py-3.5 border-b border-border bg-surface flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-center gap-3 min-w-0">
                  <Link
                    to="/connect"
                    className="md:hidden p-2 rounded-control hover:bg-canvas text-muted-strong"
                    aria-label="Back to chats"
                  >
                    <ArrowLeft className="w-4 h-4" />
                  </Link>
                  <Link to={`/users/${other.user_id}`} className="flex items-center gap-3 min-w-0 group">
                    {other.photos[0]?.url ? (
                      <img
                        src={resolveMediaUrl(other.photos[0].url)}
                        alt={other.display_name}
                        className="w-10 h-10 rounded-control object-cover border border-border"
                      />
                    ) : (
                      <div className="w-10 h-10 rounded-control bg-peach/40 flex items-center justify-center font-serif">
                        {other.display_name[0]}
                      </div>
                    )}
                    <div className="min-w-0">
                      <h2 className="font-serif text-xl text-ink truncate group-hover:text-terracotta transition-colors">
                        {other.display_name}, {other.age}
                      </h2>
                      <p className="text-xs text-muted-strong flex items-center gap-1 truncate">
                        <MapPin className="w-3 h-3 text-terracotta" />
                        {other.location}
                      </p>
                    </div>
                  </Link>
                </div>

                <div className="flex items-center gap-2 flex-wrap">
                  {conversation.status !== "closed" && (
                    <>
                      <Button
                        size="sm"
                        variant={showPlanner ? "secondary" : "primary"}
                        onClick={() => setShowPlanner((prev) => !prev)}
                      >
                        <CalendarHeart className="w-4 h-4" />
                        {showPlanner ? "Back to chat" : "Plan a date"}
                      </Button>

                      <Button
                        variant="secondary"
                        size="sm"
                        onClick={() => pauseMut.mutate()}
                        title="Paused conversations continue to count toward your 3 active chats"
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
                    className="p-2 rounded-control border border-border bg-surface hover:bg-error/10 text-muted-strong hover:text-error transition-colors"
                    title="Report or Block"
                  >
                    <Flag className="w-4 h-4" />
                  </button>
                </div>
              </div>

              {/* Embedded Date Planner OR Chat Messages */}
              {showPlanner ? (
                <DatePlannerPanel
                  conversation={conversation}
                  onBackToChat={() => setShowPlanner(false)}
                />
              ) : (
                <>
                  {conversation.status === "paused" && (
                    <div className="px-5 py-2.5 bg-sage-soft border-b border-sage/30 text-[13px] text-ink flex items-center justify-between gap-3">
                      <span>This conversation is paused (still holds 1 of 3 chat slots).</span>
                      <button onClick={() => pauseMut.mutate()} className="font-medium text-success underline">
                        Resume
                      </button>
                    </div>
                  )}

                  {conversation.status !== "closed" && closeRequestedByOther && (
                    <div className="px-5 py-2.5 bg-peach/55 border-b border-terracotta/35 text-[13px] text-ink flex flex-wrap items-center justify-between gap-2">
                      <span>
                        <strong>{other.display_name}</strong> proposed closing this chat mutually.
                      </span>
                      <Button size="sm" onClick={() => closeMut.mutate(false)}>
                        Confirm Close
                      </Button>
                    </div>
                  )}

                  {conversation.status !== "closed" && closeRequestedByMe && (
                    <div className="px-5 py-2.5 bg-canvas border-b border-border text-[13px] text-muted-strong flex flex-wrap items-center justify-between gap-2">
                      <span>Waiting for {other.display_name} to confirm wrap-up.</span>
                      <button onClick={() => closeMut.mutate(true)} className="text-xs underline hover:text-ink">
                        Close immediately
                      </button>
                    </div>
                  )}

                  {latestPlan && (
                    <button
                      type="button"
                      onClick={() => setShowPlanner(true)}
                      className="w-full text-left px-5 py-2.5 bg-sage-soft/80 border-b border-sage/25 flex items-center justify-between gap-3 text-[13px] hover:bg-sage-soft transition-colors"
                    >
                      <span className="text-ink truncate">
                        Date plan v{latestPlan.version}: <strong>{latestPlan.itinerary.title}</strong> (₹
                        {latestPlan.itinerary.total_estimated_cost_inr})
                      </span>
                      <Tag tone="sage" className="shrink-0 capitalize">
                        {latestPlan.status.replace("_", " ")}
                      </Tag>
                    </button>
                  )}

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
                                <button
                                  type="button"
                                  onClick={() => setShowPlanner(true)}
                                  className="inline-block mt-1.5 text-success underline underline-offset-4 font-medium"
                                >
                                  Open date itinerary →
                                </button>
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

                  {errorMsg && <div className="px-4 py-2 bg-error/10 text-xs text-error">{errorMsg}</div>}

                  {conversation.status === "closed" ? (
                    <div className="p-4 border-t border-border bg-canvas text-center text-[13px] text-muted-strong">
                      This conversation is closed.
                    </div>
                  ) : (
                    <div className="p-4 border-t border-border bg-surface space-y-2">
                      <form onSubmit={handleSend} className="flex items-center gap-2.5">
                        <input
                          type="text"
                          disabled={conversation.status === "paused" || sendMut.isPending}
                          value={draft}
                          onChange={(e) => setDraft(e.target.value)}
                          placeholder={
                            conversation.status === "paused"
                              ? "Conversation paused — resume to write..."
                              : `Message ${other.display_name}...`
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
                          <span>Ready to meet offline? Click Plan a date above.</span>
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
                </>
              )}
            </>
          )}
        </div>
      </div>

      {showSafety && other && conversation && (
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
