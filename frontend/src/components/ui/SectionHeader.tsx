import React from "react";

interface SectionHeaderProps {
  eyebrow?: string;
  eyebrowTone?: "terracotta" | "sage" | "muted";
  title: string;
  subtitle?: string;
  action?: React.ReactNode;
}

const EYEBROW_TONES = {
  terracotta: "text-terracotta",
  sage: "text-sage",
  muted: "text-muted-strong",
};

export function SectionHeader({
  eyebrow,
  eyebrowTone = "terracotta",
  title,
  subtitle,
  action,
}: SectionHeaderProps) {
  return (
    <div className="flex flex-wrap items-end justify-between gap-4">
      <div className="max-w-2xl">
        {eyebrow && (
          <p className={`text-[13px] font-medium ${EYEBROW_TONES[eyebrowTone]} mb-1`}>
            {eyebrow}
          </p>
        )}
        <h1 className="font-serif text-3xl sm:text-[36px] leading-[1.15] text-ink">{title}</h1>
        {subtitle && (
          <p className="text-[15px] text-muted-strong mt-1.5 leading-relaxed">{subtitle}</p>
        )}
      </div>
      {action && <div className="shrink-0">{action}</div>}
    </div>
  );
}
