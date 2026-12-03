import React, { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, ShieldBan, X } from "lucide-react";
import { api, ApiError } from "../lib/api";
import { Button } from "./ui";

interface SafetyModalProps {
  targetUserId: string;
  targetName: string;
  contextType?: "profile" | "conversation" | "activity" | "general";
  contextId?: string;
  onClose: () => void;
  onBlocked?: () => void;
}

const REPORT_REASONS = [
  "Harassment or disrespectful behavior",
  "Fake profile or impersonation",
  "Inappropriate content or photos",
  "Off-platform safety concern",
  "Spam or commercial solicitation",
  "Suspected underage user",
];

export function SafetyModal({
  targetUserId,
  targetName,
  contextType = "general",
  contextId,
  onClose,
  onBlocked,
}: SafetyModalProps) {
  const queryClient = useQueryClient();
  const [mode, setMode] = useState<"report" | "block">("report");
  const [reason, setReason] = useState(REPORT_REASONS[0]);
  const [description, setDescription] = useState("");
  const [alsoBlock, setAlsoBlock] = useState(true);
  const [doneMsg, setDoneMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  const reportMut = useMutation({
    mutationFn: async () => {
      await api.post("/safety/reports", {
        reported_user_id: targetUserId,
        context_type: contextType,
        context_id: contextId,
        reason,
        description,
      });
      if (alsoBlock) {
        await api.post("/safety/blocks", { blocked_user_id: targetUserId });
      }
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["discovery"] });
      queryClient.invalidateQueries({ queryKey: ["conversations"] });
      queryClient.invalidateQueries({ queryKey: ["safety"] });
      setDoneMsg(
        alsoBlock
          ? `Report submitted and ${targetName} has been blocked.`
          : `Report submitted for review.`
      );
      if (alsoBlock && onBlocked) {
        onBlocked();
      }
    },
    onError: (e: unknown) => setErr(e instanceof ApiError ? e.message : "Could not submit report."),
  });

  const blockMut = useMutation({
    mutationFn: () => api.post("/safety/blocks", { blocked_user_id: targetUserId }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["discovery"] });
      queryClient.invalidateQueries({ queryKey: ["conversations"] });
      queryClient.invalidateQueries({ queryKey: ["safety"] });
      setDoneMsg(`${targetName} has been blocked. Any shared chat slot has been released.`);
      if (onBlocked) {
        onBlocked();
      }
    },
    onError: (e: unknown) => setErr(e instanceof ApiError ? e.message : "Could not block user."),
  });

  const handleReportSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setErr(null);
    if (description.trim().length < 10) {
      setErr("Please include at least 10 characters describing what happened.");
      return;
    }
    reportMut.mutate();
  };

  return (
    <div className="fixed inset-0 z-50 bg-ink/40 backdrop-blur-[2px] flex items-center justify-center p-4">
      <div className="bg-surface border border-border rounded-card max-w-md w-full p-6 shadow-sheet">
        <div className="flex items-center justify-between mb-4">
          <h3 className="font-serif text-xl text-ink">Safety actions for {targetName}</h3>
          <button
            onClick={onClose}
            aria-label="Close safety dialog"
            className="p-2 rounded-control hover:bg-canvas text-muted-strong"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {doneMsg ? (
          <div className="space-y-4">
            <p className="text-sm text-success bg-sage-soft border border-sage/30 rounded-control p-4">
              {doneMsg}
            </p>
            <Button onClick={onClose} variant="secondary" className="w-full">
              Done
            </Button>
          </div>
        ) : (
          <>
            <div className="flex gap-2 p-1 rounded-control bg-canvas border border-border mb-4">
              <button
                type="button"
                onClick={() => setMode("report")}
                className={`flex-1 py-2 rounded-control text-[13px] font-medium flex items-center justify-center gap-1.5 transition-colors ${
                  mode === "report" ? "bg-surface text-ink border border-border" : "text-muted-strong"
                }`}
              >
                <AlertTriangle className="w-3.5 h-3.5" />
                Report User
              </button>
              <button
                type="button"
                onClick={() => setMode("block")}
                className={`flex-1 py-2 rounded-control text-[13px] font-medium flex items-center justify-center gap-1.5 transition-colors ${
                  mode === "block" ? "bg-surface text-ink border border-border" : "text-muted-strong"
                }`}
              >
                <ShieldBan className="w-3.5 h-3.5" />
                Block Only
              </button>
            </div>

            {err && (
              <p className="text-[13px] text-error bg-error/10 border border-error/25 rounded-control p-3 mb-3">
                {err}
              </p>
            )}

            {mode === "report" ? (
              <form onSubmit={handleReportSubmit} className="space-y-4">
                <div>
                  <label className="block text-[13px] font-medium text-ink mb-1.5">Reason</label>
                  <select
                    value={reason}
                    onChange={(e) => setReason(e.target.value)}
                    className="w-full rounded-control border border-border bg-canvas px-3 py-2.5 text-sm text-ink"
                  >
                    {REPORT_REASONS.map((r) => (
                      <option key={r} value={r}>
                        {r}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="block text-[13px] font-medium text-ink mb-1.5">
                    Details (private to safety review)
                  </label>
                  <textarea
                    rows={3}
                    value={description}
                    onChange={(e) => setDescription(e.target.value)}
                    placeholder="Share context so our team can take appropriate action..."
                    className="w-full rounded-control border border-border bg-canvas px-3 py-2.5 text-sm text-ink"
                  />
                </div>

                <label className="flex items-start gap-2.5 text-[13px] text-ink cursor-pointer">
                  <input
                    type="checkbox"
                    checked={alsoBlock}
                    onChange={(e) => setAlsoBlock(e.target.checked)}
                    className="mt-0.5 rounded border-border text-terracotta"
                  />
                  <span>Also block {targetName} immediately (closes any active chat)</span>
                </label>

                <Button type="submit" variant="danger" disabled={reportMut.isPending} className="w-full">
                  {reportMut.isPending ? "Submitting..." : "Submit Report"}
                </Button>
              </form>
            ) : (
              <div className="space-y-4">
                <p className="text-sm text-muted-strong leading-relaxed">
                  Blocking <strong className="text-ink">{targetName}</strong> hides both profiles from each other
                  across Discover and Friends, prevents new notes, and closes any shared conversation so your slot is
                  freed immediately.
                </p>
                <Button
                  variant="danger"
                  onClick={() => blockMut.mutate()}
                  disabled={blockMut.isPending}
                  className="w-full"
                >
                  {blockMut.isPending ? "Blocking..." : `Confirm Block ${targetName}`}
                </Button>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}
