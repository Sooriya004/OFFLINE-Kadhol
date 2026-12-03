import React from "react";

interface TagProps extends React.HTMLAttributes<HTMLSpanElement> {
  tone?: "default" | "peach" | "sage" | "success" | "warning";
}

const TONE_MAP = {
  default: "bg-surface text-ink border-border",
  peach: "bg-peach/55 text-ink border-terracotta/40",
  sage: "bg-sage-soft text-success border-sage/35",
  success: "bg-sage-soft text-success border-success/35",
  warning: "bg-peach/70 text-ink border-terracotta/50",
};

export function Tag({ tone = "default", className = "", children, ...props }: TagProps) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-control border text-xs font-medium ${TONE_MAP[tone]} ${className}`}
      {...props}
    >
      {children}
    </span>
  );
}

interface FilterChipProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  active?: boolean;
  accent?: "terracotta" | "sage";
}

export function FilterChip({
  active = false,
  accent = "terracotta",
  className = "",
  children,
  ...props
}: FilterChipProps) {
  const activeStyle =
    accent === "sage"
      ? "bg-sage text-surface border-sage"
      : "bg-peach/65 text-ink border-terracotta";

  return (
    <button
      type="button"
      className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-control border text-[13px] font-medium transition-colors duration-150 ease-editorial ${
        active
          ? activeStyle
          : "bg-surface text-muted-strong border-border hover:border-ink/40 hover:text-ink"
      } ${className}`}
      {...props}
    >
      {children}
    </button>
  );
}
