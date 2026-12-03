import { MessageSquarePlus } from "lucide-react";

interface PromptCardProps {
  question: string;
  answer: string;
  onComment?: () => void;
  actionLabel?: string;
}

export function PromptCard({
  question,
  answer,
  onComment,
  actionLabel = "Leave a note on this",
}: PromptCardProps) {
  return (
    <div className="rounded-card bg-canvas/70 border border-border p-5 sm:p-6 transition-colors duration-200 ease-editorial hover:border-terracotta/50">
      <p className="text-[13px] font-medium text-muted-strong leading-snug">{question}</p>
      <p className="font-serif text-lg sm:text-[21px] text-ink mt-2.5 leading-[1.35]">{answer}</p>
      {onComment && (
        <div className="mt-4 pt-3 border-t border-border/70 flex items-center justify-between">
          <button
            type="button"
            onClick={onComment}
            className="inline-flex items-center gap-2 text-[13px] font-medium text-terracotta hover:text-terracotta-hover transition-colors duration-150"
          >
            <MessageSquarePlus className="w-4 h-4" />
            {actionLabel}
          </button>
        </div>
      )}
    </div>
  );
}
