import React, { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Send, Sparkles, X } from "lucide-react";
import { api, ApiError } from "../lib/api";
import { Button } from "./ui";

interface LikeComposerModalProps {
  receiverId: string;
  receiverName: string;
  targetType: "prompt" | "photo" | "profile";
  targetId?: string;
  targetPreview: string;
  onClose: () => void;
  onSuccess: () => void;
}

export function LikeComposerModal({
  receiverId,
  receiverName,
  targetType,
  targetId,
  targetPreview,
  onClose,
  onSuccess,
}: LikeComposerModalProps) {
  const queryClient = useQueryClient();
  const [comment, setComment] = useState("");
  const [error, setError] = useState<string | null>(null);

  const sendMut = useMutation({
    mutationFn: () =>
      api.post("/likes", {
        receiver_id: receiverId,
        target_type: targetType,
        target_id: targetId,
        target_preview: targetPreview,
        comment,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["discovery"] });
      queryClient.invalidateQueries({ queryKey: ["likes", "sent"] });
      onSuccess();
    },
    onError: (e: unknown) => {
      setError(e instanceof ApiError ? e.message : "Could not send your note.");
    },
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (comment.trim().length < 5) {
      setError("Write a specific response (at least 5 characters) — OFFLINE has no silent likes.");
      return;
    }
    sendMut.mutate();
  };

  return (
    <div className="fixed inset-0 z-50 bg-ink/40 backdrop-blur-[2px] flex items-end sm:items-center justify-center p-0 sm:p-4">
      <div className="bg-surface border border-border rounded-t-card sm:rounded-card max-w-lg w-full p-6 shadow-sheet">
        <div className="flex items-start justify-between gap-3 mb-4">
          <div>
            <span className="text-[13px] font-medium text-terracotta inline-flex items-center gap-1.5">
              <Sparkles className="w-3.5 h-3.5" />
              Intentional note for {receiverName}
            </span>
            <h3 className="font-serif text-2xl text-ink mt-1">Start with what caught your eye</h3>
          </div>
          <button
            onClick={onClose}
            aria-label="Close note composer"
            className="p-2 rounded-control hover:bg-canvas text-muted-strong transition-colors"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="rounded-card bg-canvas border border-border p-4 mb-4">
          <p className="text-xs font-medium text-muted-strong mb-1">Replying to {targetType}</p>
          <p className="font-serif text-base text-ink italic">&ldquo;{targetPreview}&rdquo;</p>
        </div>

        {error && (
          <p className="text-[13px] text-error bg-error/10 border border-error/25 rounded-control p-3 mb-3">
            {error}
          </p>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <textarea
              rows={3}
              autoFocus
              value={comment}
              onChange={(e) => setComment(e.target.value)}
              placeholder="Ask a real question or share a thoughtful reaction..."
              className="w-full rounded-control border border-border bg-canvas px-4 py-3 text-[15px] text-ink placeholder:text-muted focus:outline-none"
            />
            <div className="flex justify-between text-xs text-muted mt-1.5">
              <span>No blank likes — thoughtful openers invite real replies.</span>
              <span>{comment.trim().length}/400</span>
            </div>
          </div>

          <div className="flex gap-3">
            <Button type="button" variant="secondary" onClick={onClose} className="flex-1">
              Cancel
            </Button>
            <Button type="submit" disabled={sendMut.isPending} className="flex-1">
              <Send className="w-4 h-4" />
              {sendMut.isPending ? "Sending..." : "Send Note"}
            </Button>
          </div>
        </form>
      </div>
    </div>
  );
}
