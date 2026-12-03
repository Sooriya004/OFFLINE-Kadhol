import React from "react";

type ButtonVariant = "primary" | "secondary" | "tertiary" | "sage" | "danger";
type ButtonSize = "sm" | "md" | "lg";

export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  size?: ButtonSize;
}

const VARIANT_CLASSES: Record<ButtonVariant, string> = {
  primary:
    "bg-terracotta text-surface hover:bg-terracotta-hover border border-transparent",
  secondary:
    "bg-surface text-ink border border-ink/80 hover:bg-peach/35",
  tertiary:
    "bg-transparent text-ink hover:bg-peach/30 border border-transparent",
  sage:
    "bg-sage text-surface hover:bg-success border border-transparent",
  danger:
    "bg-error text-surface hover:bg-error/90 border border-transparent",
};

const SIZE_CLASSES: Record<ButtonSize, string> = {
  sm: "px-3.5 py-2 text-[13px]",
  md: "px-4 py-2.5 text-sm",
  lg: "px-5 py-3 text-sm",
};

export function Button({
  variant = "primary",
  size = "md",
  className = "",
  type = "button",
  children,
  ...props
}: ButtonProps) {
  return (
    <button
      type={type}
      className={`inline-flex items-center justify-center gap-2 rounded-control font-medium transition-colors duration-200 ease-editorial disabled:opacity-50 disabled:pointer-events-none ${VARIANT_CLASSES[variant]} ${SIZE_CLASSES[size]} ${className}`}
      {...props}
    >
      {children}
    </button>
  );
}
