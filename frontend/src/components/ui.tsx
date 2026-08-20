import React from "react";

export function Button({
  variant = "primary",
  className = "",
  ...props
}: React.ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: "primary" | "secondary" | "danger" | "ghost";
}) {
  const base =
    "inline-flex items-center justify-center gap-2 rounded-lg px-4 py-2 text-sm font-medium transition-colors disabled:opacity-40 disabled:cursor-not-allowed";
  const variants: Record<string, string> = {
    primary: "bg-brand-600 text-white hover:bg-brand-700 shadow-sm",
    secondary: "bg-white text-ink-700 border border-ink-300 hover:bg-ink-100",
    danger: "bg-danger-500 text-white hover:bg-danger-700",
    ghost: "text-ink-700 hover:bg-ink-100",
  };
  return <button className={`${base} ${variants[variant]} ${className}`} {...props} />;
}

export function Card({
  className = "",
  children,
}: {
  className?: string;
  children: React.ReactNode;
}) {
  return (
    <div className={`rounded-xl border border-ink-300/60 bg-white shadow-card ${className}`}>
      {children}
    </div>
  );
}

export function Badge({
  tone = "neutral",
  children,
}: {
  tone?: "neutral" | "success" | "warning" | "danger" | "info";
  children: React.ReactNode;
}) {
  const tones: Record<string, string> = {
    neutral: "bg-ink-100 text-ink-700",
    success: "bg-ok-50 text-ok-700",
    warning: "bg-warn-50 text-warn-700",
    danger: "bg-danger-50 text-danger-700",
    info: "bg-brand-50 text-brand-700",
  };
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium ${tones[tone]}`}
    >
      {children}
    </span>
  );
}

export function StatusBadge({ status }: { status: string }) {
  const map: Record<string, { tone: "neutral" | "success" | "warning" | "danger" | "info"; label: string }> = {
    UPLOADED: { tone: "info", label: "Uploaded" },
    READY_TO_SIGN: { tone: "info", label: "Ready to sign" },
    SIGNING: { tone: "warning", label: "Signing..." },
    SIGNED: { tone: "success", label: "Signed" },
    VERIFIED: { tone: "success", label: "Verified" },
    FAILED: { tone: "danger", label: "Failed" },
  };
  const cfg = map[status] ?? { tone: "neutral" as const, label: status };
  return <Badge tone={cfg.tone}>{cfg.label}</Badge>;
}
