import { useEffect, useState } from "react";
import { Sparkles, Check, Send, RefreshCw, Lock, HeartHandshake, MapPin, Compass } from "lucide-react";
import { Link } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AppShell } from "../components/AppShell";
import { LikeComposerModal } from "../components/LikeComposerModal";
import { Button, Card, SectionHeader, Tag } from "../components/ui";
import { api, ApiError, INTENTION_LABELS, resolveMediaUrl } from "../lib/api";
import type { AIMatchDashboardOut, AIInterviewOut, WeeklyAIMatchOut } from "../types/api";

export function AIMatchPage() {
  const queryClient = useQueryClient();
  const [replyText, setReplyText] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [sentNoteBanner, setSentNoteBanner] = useState<string | null>(null);
  const [showNoteModal, setShowNoteModal] = useState(false);

  const { data: dashboard, isLoading } = useQuery({
    queryKey: ["ai-match", "dashboard"],
    queryFn: () => api.get<AIMatchDashboardOut>("/ai-match"),
  });

  const startMut = useMutation({
    mutationFn: (reset: boolean = false) =>
      api.post<AIInterviewOut>(`/ai-match/interview/start?reset=${reset ? "true" : "false"}`),
    onSuccess: () => {
      setError(null);
      queryClient.invalidateQueries({ queryKey: ["ai-match"] });
    },
    onError: (err) => setError(err instanceof ApiError ? err.message : "Could not start conversation."),
  });

  const replyMut = useMutation({
    mutationFn: (message: string) => api.post<AIInterviewOut>("/ai-match/interview/reply", { message }),
    onSuccess: () => {
      setReplyText("");
      setError(null);
      queryClient.invalidateQueries({ queryKey: ["ai-match"] });
    },
    onError: (err) => setError(err instanceof ApiError ? err.message : "Could not send your message."),
  });

  const completeMut = useMutation({
    mutationFn: () => api.post<AIInterviewOut>("/ai-match/interview/complete"),
    onSuccess: () => {
      setError(null);
      queryClient.invalidateQueries({ queryKey: ["ai-match"] });
      queryClient.invalidateQueries({ queryKey: ["discovery"] });
    },
    onError: (err) => setError(err instanceof ApiError ? err.message : "Could not distill wavelength yet."),
  });

  const weeklyMatchMut = useMutation({
    mutationFn: () => api.post<WeeklyAIMatchOut>("/ai-match/generate-weekly"),
    onSuccess: () => {
      setError(null);
      queryClient.invalidateQueries({ queryKey: ["ai-match"] });
    },
    onError: (err) => setError(err instanceof ApiError ? err.message : "Could not generate weekly match."),
  });

  const interview = dashboard?.interview;
  const latestMatch = dashboard?.latest_match;

  // Automatically begin the first greeting if arriving with ?autostart=1 and no interview yet
  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    if (params.get("autostart") === "1" && !isLoading && dashboard && !dashboard.interview && !startMut.isPending) {
      startMut.mutate(false);
    }
  }, [isLoading, dashboard]); // eslint-disable-line react-hooks/exhaustive-deps

  const handleSendReply = (e: React.FormEvent) => {
    e.preventDefault();
    if (!replyText.trim() || replyMut.isPending) return;
    replyMut.mutate(replyText.trim());
  };

  const traits = (interview?.extracted_traits || {}) as {
    social_energy?: string;
    communication_style?: string;
    core_values?: string[];
    keywords?: string[];
  };

  return (
    <AppShell>
      <div className="space-y-8">
        <SectionHeader
          eyebrow="AI Match • Weekly Wavelength"
          title="Find someone on your true frequency"
          subtitle="Have an unhurried, human conversation so OFFLINE understands what actually makes you feel alive and understood. Once a week, we introduce one grounded match with the reasons why you align."
        />

        {error && (
          <div className="rounded-card bg-error/10 border border-error/25 px-4 py-3 text-sm text-error">
            {error}
          </div>
        )}

        {sentNoteBanner && (
          <div className="rounded-card bg-sage-soft border border-sage/35 px-4 py-3 text-sm text-success">
            {sentNoteBanner}
          </div>
        )}

        {isLoading ? (
          <div className="rounded-card bg-surface border border-border p-8 animate-pulse h-80" />
        ) : (
          <div className="grid lg:grid-cols-12 gap-6 items-start">
            {/* Left / Primary: Self-Exploration Wavelength Conversation */}
            <div className="lg:col-span-7 space-y-5">
              <Card className="p-5 sm:p-7 space-y-5">
                <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border pb-4">
                  <div>
                    <p className="text-xs font-medium text-terracotta inline-flex items-center gap-1.5">
                      <Sparkles className="w-3.5 h-3.5" />
                      {interview?.status === "completed" ? "Wavelength portrait ready" : "Deep self-exploration chat"}
                    </p>
                    <h2 className="font-serif text-2xl text-ink mt-0.5">
                      Talk naturally — no checklist, no rush
                    </h2>
                  </div>

                  {interview && (
                    <Button
                      variant="tertiary"
                      size="sm"
                      onClick={() => startMut.mutate(true)}
                      disabled={startMut.isPending}
                    >
                      <RefreshCw className="w-3.5 h-3.5" />
                      Start fresh
                    </Button>
                  )}
                </div>

                {!interview ? (
                  <div className="py-6 space-y-4">
                    <p className="text-[15px] text-ink/90 leading-relaxed">
                      Instead of generic checkboxes, spend three quiet minutes talking with OFFLINE&apos;s
                      Wavelength Guide — exploring how you recharge, what kind of conversations energize you,
                      your real-world joys, and what lasting partnership feels like to you.
                    </p>
                    <div className="flex flex-wrap gap-3">
                      <Button onClick={() => startMut.mutate(false)} disabled={startMut.isPending}>
                        <Sparkles className="w-4 h-4" />
                        {startMut.isPending ? "Opening conversation..." : "Begin Wavelength Chat"}
                      </Button>
                    </div>
                  </div>
                ) : (
                  <>
                    {/* Completed Wavelength Summary Banner */}
                    {interview.status === "completed" && interview.summary_narrative && (
                      <div className="rounded-card bg-peach/35 border border-terracotta/25 p-4 space-y-3">
                        <div className="flex items-center justify-between gap-2">
                          <span className="text-xs font-medium text-terracotta inline-flex items-center gap-1.5">
                            <Check className="w-3.5 h-3.5" />
                            Your Wavelength Portrait
                          </span>
                          {traits.communication_style && (
                            <Tag>{traits.communication_style}</Tag>
                          )}
                        </div>
                        <p className="text-[14px] text-ink leading-relaxed">{interview.summary_narrative}</p>
                        {Array.isArray(traits.core_values) && traits.core_values.length > 0 && (
                          <div className="flex flex-wrap gap-1.5 pt-1">
                            {traits.core_values.map((val) => (
                              <Tag key={val} tone="sage">
                                {val}
                              </Tag>
                            ))}
                          </div>
                        )}
                      </div>
                    )}

                    {/* Conversational Dialogue */}
                    <div className="space-y-3 max-h-[380px] overflow-y-auto pr-1">
                      {interview.transcript.map((msg, i) => (
                        <div
                          key={i}
                          className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}
                        >
                          <div
                            className={`max-w-[85%] rounded-card px-4 py-3 text-[14px] leading-relaxed border ${
                              msg.role === "user"
                                ? "bg-terracotta text-surface border-terracotta"
                                : "bg-canvas text-ink border-border"
                            }`}
                          >
                            {msg.content}
                          </div>
                        </div>
                      ))}
                    </div>

                    {/* Input Box */}
                    <form onSubmit={handleSendReply} className="space-y-3 pt-2 border-t border-border">
                      <textarea
                        rows={2}
                        value={replyText}
                        onChange={(e) => setReplyText(e.target.value)}
                        placeholder="Answer honestly in your own words..."
                        className="w-full rounded-control border border-border bg-canvas px-3.5 py-2.5 text-sm text-ink focus:outline-none focus:border-terracotta"
                      />
                      <div className="flex flex-wrap items-center justify-between gap-3">
                        <span className="text-xs text-muted-strong">
                          {interview.turn_count === 0
                            ? "Share a quick thought to get started."
                            : `${interview.turn_count} reflection${interview.turn_count === 1 ? "" : "s"} shared`}
                        </span>

                        <div className="flex flex-wrap items-center gap-2.5">
                          {interview.turn_count >= 1 && (
                            <Button
                              type="button"
                              variant="secondary"
                              size="sm"
                              onClick={() => completeMut.mutate()}
                              disabled={completeMut.isPending}
                            >
                              <Check className="w-3.5 h-3.5" />
                              {completeMut.isPending
                                ? "Distilling..."
                                : interview.status === "completed"
                                ? "Refresh Portrait"
                                : "Capture My Wavelength"}
                            </Button>
                          )}
                          <Button type="submit" size="sm" disabled={!replyText.trim() || replyMut.isPending}>
                            <Send className="w-3.5 h-3.5" />
                            {replyMut.isPending ? "Listening..." : "Send"}
                          </Button>
                        </div>
                      </div>
                    </form>
                  </>
                )}
              </Card>
            </div>

            {/* Right: 1 Free Weekly Wavelength Match */}
            <div className="lg:col-span-5 space-y-5">
              <Card className="p-5 sm:p-6 space-y-5">
                <div className="flex items-start justify-between gap-2 border-b border-border pb-4">
                  <div>
                    <p className="text-xs font-medium text-sage">Weekly Introduction</p>
                    <h2 className="font-serif text-2xl text-ink mt-0.5">Your Wavelength Match</h2>
                  </div>
                  <Tag tone={dashboard?.is_eligible_for_free_match ? "sage" : "default"}>
                    {dashboard?.is_eligible_for_free_match ? "1 free match ready" : `Next in ${dashboard?.days_remaining}d`}
                  </Tag>
                </div>

                {!latestMatch ? (
                  <div className="space-y-4 py-2">
                    <p className="text-[14px] text-muted-strong leading-relaxed">
                      Once a week, we thoughtfully introduce one person who moves at your emotional pace,
                      shares your real-world curiosities, and feels like a genuine long-term fit.
                    </p>
                    <Button
                      className="w-full"
                      disabled={interview?.status !== "completed" || weeklyMatchMut.isPending}
                      onClick={() => weeklyMatchMut.mutate()}
                    >
                      <Sparkles className="w-4 h-4" />
                      {weeklyMatchMut.isPending
                        ? "Finding someone on your frequency..."
                        : interview?.status === "completed"
                        ? "Reveal This Week's Free Match"
                        : "Finish Wavelength Chat First"}
                    </Button>
                  </div>
                ) : (
                  <div className="space-y-5">
                    <div className="flex gap-4 items-center">
                      {latestMatch.matched_user.photos[0] && (
                        <img
                          src={resolveMediaUrl(latestMatch.matched_user.photos[0].url)}
                          alt={latestMatch.matched_user.display_name}
                          className="w-20 h-24 object-cover rounded-card border border-border shrink-0"
                        />
                      )}
                      <div className="space-y-1 min-w-0">
                        <div className="flex flex-wrap items-center gap-2">
                          <Link
                            to={`/users/${latestMatch.matched_user.user_id}`}
                            className="font-serif text-2xl text-ink hover:text-terracotta transition-colors"
                          >
                            {latestMatch.matched_user.display_name}, {latestMatch.matched_user.age}
                          </Link>
                        </div>
                        <p className="text-xs text-muted-strong inline-flex items-center gap-1">
                          <MapPin className="w-3.5 h-3.5 text-terracotta" />
                          {latestMatch.matched_user.location}
                        </p>
                        <div>
                          <Tag tone="peach">
                            <HeartHandshake className="w-3 h-3 text-terracotta" />
                            {Math.round(latestMatch.compatibility_score)}% Frequency •{" "}
                            {INTENTION_LABELS[latestMatch.matched_user.relationship_intention] ||
                              latestMatch.matched_user.relationship_intention}
                          </Tag>
                        </div>
                      </div>
                    </div>

                    <div className="rounded-card bg-peach/30 border border-terracotta/25 p-3.5">
                      <p className="text-[14px] font-medium text-ink leading-snug">
                        “{latestMatch.frequency_headline}”
                      </p>
                    </div>

                    <div className="space-y-2.5">
                      <p className="text-xs font-medium uppercase tracking-wide text-muted-strong">
                        Why you&apos;re on the same wavelength
                      </p>
                      <ul className="space-y-2">
                        {latestMatch.reasons.map((reason, idx) => (
                          <li key={idx} className="text-[13.5px] text-ink/90 leading-relaxed flex gap-2 items-start">
                            <Sparkles className="w-3.5 h-3.5 text-terracotta shrink-0 mt-1" />
                            <span>{reason}</span>
                          </li>
                        ))}
                      </ul>
                    </div>

                    <div className="pt-2 border-t border-border flex flex-wrap gap-2.5 justify-between items-center">
                      <Link
                        to={`/users/${latestMatch.matched_user.user_id}`}
                        className="text-[13px] font-medium text-muted-strong hover:text-ink underline underline-offset-4"
                      >
                        Read full profile
                      </Link>
                      <Button size="sm" onClick={() => setShowNoteModal(true)}>
                        Write a Note
                      </Button>
                    </div>

                    {!dashboard?.is_eligible_for_free_match && (
                      <div className="rounded-control bg-canvas border border-border p-3 text-xs text-muted-strong flex items-center gap-2">
                        <Lock className="w-3.5 h-3.5 text-muted shrink-0" />
                        <span>
                          Free weekly wavelength match active — your next complimentary introduction opens in{" "}
                          <strong>{dashboard?.days_remaining} day(s)</strong>.
                        </span>
                      </div>
                    )}

                    {dashboard?.is_eligible_for_free_match && (
                      <Button
                        variant="secondary"
                        size="sm"
                        className="w-full"
                        onClick={() => weeklyMatchMut.mutate()}
                        disabled={weeklyMatchMut.isPending}
                      >
                        <Compass className="w-3.5 h-3.5" />
                        {weeklyMatchMut.isPending ? "Finding..." : "Reveal This Week's Match"}
                      </Button>
                    )}
                  </div>
                )}
              </Card>
            </div>
          </div>
        )}
      </div>

      {showNoteModal && latestMatch && (
        <LikeComposerModal
          receiverId={latestMatch.matched_user.user_id}
          receiverName={latestMatch.matched_user.display_name}
          targetType="profile"
          targetPreview={`Weekly Wavelength Match: ${latestMatch.frequency_headline}`}
          onClose={() => setShowNoteModal(false)}
          onSuccess={() => {
            setShowNoteModal(false);
            setSentNoteBanner(`Sent your thoughtful note to ${latestMatch.matched_user.display_name}.`);
            queryClient.invalidateQueries({ queryKey: ["likes"] });
          }}
        />
      )}
    </AppShell>
  );
}
