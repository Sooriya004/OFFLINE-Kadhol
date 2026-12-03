import { Briefcase, GraduationCap, Heart, MapPin, Ruler, Sparkles, Wine } from "lucide-react";
import type { ProfilePublicOut } from "../types/api";

export function formatHeight(cm?: number | null): string | null {
  if (!cm) return null;
  const totalInches = Math.round(cm / 2.54);
  const feet = Math.floor(totalInches / 12);
  const inches = totalInches % 12;
  return `${cm} cm (${feet}'${inches}")`;
}

export function HingeVitalsStrip({ profile }: { profile: ProfilePublicOut }) {
  const heightLabel = formatHeight(profile.height_cm);
  const items: { icon: typeof Ruler; text: string }[] = [];

  if (heightLabel) items.push({ icon: Ruler, text: heightLabel });
  if (profile.hometown) items.push({ icon: MapPin, text: `From ${profile.hometown}` });
  if (profile.education_level) items.push({ icon: GraduationCap, text: profile.education_level });
  if (profile.occupation_or_college) items.push({ icon: Briefcase, text: profile.occupation_or_college });
  if (profile.languages) items.push({ icon: Sparkles, text: profile.languages });
  if (profile.family_plans) items.push({ icon: Heart, text: profile.family_plans });
  if (profile.drinking || profile.smoking) {
    const habits = [
      profile.drinking ? `Drinks: ${profile.drinking}` : null,
      profile.smoking ? `Smokes: ${profile.smoking}` : null,
    ].filter(Boolean);
    if (habits.length) items.push({ icon: Wine, text: habits.join(" • ") });
  }
  if (profile.exercise || profile.pets) {
    const lifestyle = [profile.exercise, profile.pets].filter(Boolean).join(" • ");
    if (lifestyle) items.push({ icon: Sparkles, text: lifestyle });
  }

  if (items.length === 0) return null;

  return (
    <div className="flex flex-wrap gap-2">
      {items.map((item, idx) => {
        const Icon = item.icon;
        return (
          <span
            key={idx}
            className="inline-flex items-center gap-1.5 rounded-control border border-border bg-canvas px-2.5 py-1 text-xs text-muted-strong"
          >
            <Icon className="w-3.5 h-3.5 text-terracotta/80 shrink-0" />
            <span>{item.text}</span>
          </span>
        );
      })}
    </div>
  );
}
