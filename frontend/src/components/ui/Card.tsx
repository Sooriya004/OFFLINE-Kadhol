import React from "react";

export interface CardProps extends React.HTMLAttributes<HTMLDivElement> {
  padded?: boolean;
  interactive?: boolean;
}

export function Card({
  padded = true,
  interactive = false,
  className = "",
  children,
  ...props
}: CardProps) {
  return (
    <div
      className={`bg-surface border border-border rounded-card ${
        padded ? "p-5 sm:p-6" : ""
      } ${
        interactive
          ? "transition-all duration-200 ease-editorial hover:border-ink/35 hover:shadow-subtle"
          : ""
      } ${className}`}
      {...props}
    >
      {children}
    </div>
  );
}
