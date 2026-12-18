import React from "react";

export type BadgeType =
  | "sharp"
  | "blurry"
  | "duplicate"
  | "recommended"
  | "ready"
  | "processing"
  | "uploading";

interface StatusBadgeProps {
  type: BadgeType;
  label?: string;
  className?: string;
}

export const StatusBadge: React.FC<StatusBadgeProps> = ({
  type,
  label,
  className = "",
}) => {
  // Light luxury & Dark luxury color conventions:
  const configs: Record<
    BadgeType,
    { bg: string; text: string; border: string; defaultLabel: string }
  > = {
    sharp: {
      bg: "bg-emerald-50/90 dark:bg-emerald-950/40",
      text: "text-emerald-800 dark:text-emerald-300",
      border: "border-emerald-200 dark:border-emerald-800/50",
      defaultLabel: "Sharp",
    },
    blurry: {
      bg: "bg-amber-50/90 dark:bg-amber-950/40",
      text: "text-amber-800 dark:text-amber-300",
      border: "border-amber-200 dark:border-amber-700/50",
      defaultLabel: "Potentially Blurry",
    },
    duplicate: {
      bg: "bg-[#F2EAE5]/90 dark:bg-[#201D1B]",
      text: "text-[#5A524E] dark:text-[#C7BBB4]",
      border: "border-[#E8DDD7] dark:border-[rgba(255,235,225,0.10)]",
      defaultLabel: "Duplicate",
    },
    recommended: {
      bg: "bg-[#F7D8D5]/60 dark:bg-[rgba(201,130,114,0.22)]",
      text: "text-[#9C5549] dark:text-[#D99588]",
      border:
        "border-[#C98272]/35 dark:border-[rgba(201,130,114,0.35)] shadow-sm",
      defaultLabel: "★ Recommended",
    },
    ready: {
      bg: "bg-emerald-50/90 dark:bg-emerald-950/40",
      text: "text-emerald-800 dark:text-emerald-300",
      border: "border-emerald-200 dark:border-emerald-800/50",
      defaultLabel: "Ready",
    },
    processing: {
      bg: "bg-[#FDF0EE] dark:bg-[rgba(201,130,114,0.15)]",
      text: "text-[#B96F62] dark:text-[#D99588]",
      border: "border-[#F3C7C4] dark:border-[rgba(201,130,114,0.25)]",
      defaultLabel: "Processing",
    },
    uploading: {
      bg: "bg-[#F7D8D5]/40 dark:bg-[rgba(201,130,114,0.15)]",
      text: "text-[#9C5549] dark:text-[#D99588]",
      border: "border-[#C98272]/20 dark:border-[rgba(201,130,114,0.25)]",
      defaultLabel: "Uploading",
    },
  };

  const config = configs[type];

  return (
    <span
      className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-semibold border transition-colors duration-250 ${config.bg} ${config.text} ${config.border} ${className}`}
    >
      {label || config.defaultLabel}
    </span>
  );
};
