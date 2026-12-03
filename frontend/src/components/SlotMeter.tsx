import { Sparkles } from "lucide-react";
import type { SlotStatusOut } from "../types/api";

export function SlotMeter({ slotStatus }: { slotStatus: SlotStatusOut }) {
  return (
    <div className="rounded-card bg-surface border border-border p-5 sm:p-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="space-y-1.5 max-w-2xl">
          <div className="flex flex-wrap items-center gap-2.5">
            <h2 className="font-serif text-xl text-ink flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-terracotta" />
              3 intentional conversations
            </h2>
            <span
              className={`px-2.5 py-0.5 rounded-control border text-xs font-medium ${
                slotStatus.is_full
                  ? "bg-peach/65 border-terracotta/40 text-ink"
                  : "bg-sage-soft border-sage/35 text-success"
              }`}
            >
              {slotStatus.occupied_slots} of {slotStatus.max_slots} slots in use
            </span>
          </div>
          <p className="text-[14px] text-muted-strong leading-relaxed">{slotStatus.explanation}</p>
        </div>

        {/* Visual 3-Slot Pill System */}
        <div className="flex items-center gap-2 pt-1" aria-label="Conversation slot usage">
          {[0, 1, 2].map((idx) => {
            const isActive = idx < slotStatus.active_count;
            const isPaused = !isActive && idx < slotStatus.occupied_slots;
            return (
              <div key={idx} className="flex flex-col items-center gap-1">
                <div
                  title={
                    isActive
                      ? "Active conversation"
                      : isPaused
                      ? "Paused conversation (holding slot)"
                      : "Available slot"
                  }
                  className={`w-10 h-2.5 rounded-full transition-colors duration-200 ${
                    isActive
                      ? "bg-terracotta"
                      : isPaused
                      ? "bg-sage"
                      : "bg-border"
                  }`}
                />
                <span className="text-[11px] font-medium text-muted">
                  {isActive ? "Active" : isPaused ? "Paused" : "Open"}
                </span>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
