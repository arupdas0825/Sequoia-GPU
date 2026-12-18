import React from "react";

interface BrandProps {
  className?: string;
  size?: "xs" | "sm" | "md" | "lg" | "xl";
}

/**
 * SequoiaMark
 * Compact, iconic brand mark utilizing the official Sequoia emblem.
 * Perfectly styled for Light Luxury (crisp cream & rose-gold)
 * and Dark Luxury (warm charcoal studio elevated surface).
 */
export const SequoiaMark: React.FC<BrandProps & { animate?: boolean }> = ({
  className = "",
  size = "md",
  animate = false,
}) => {
  const sizeMap = {
    xs: "w-6 h-6",
    sm: "w-8 h-8",
    md: "w-10 h-10",
    lg: "w-14 h-14",
    xl: "w-20 h-20",
  };

  return (
    <div
      className={`relative inline-flex items-center justify-center rounded-xl overflow-hidden shadow-sm border transition-colors duration-250 border-[#C98272]/25 bg-white dark:border-[rgba(201,130,114,0.30)] dark:bg-[#24201E] dark:shadow-[0_4px_16px_rgba(0,0,0,0.35)] ${sizeMap[size]} ${
        animate ? "animate-pulse" : ""
      } ${className}`}
    >
      <img
        src="/logo.jpeg"
        alt="Sequoia"
        className="w-full h-full object-cover transform hover:scale-105 transition-transform duration-300"
        loading="eager"
      />
    </div>
  );
};

/**
 * SequoiaWordmark
 * Editorial typographic wordmark with rose-gold accent and tagline.
 * Light: Deep charcoal text (#171717)
 * Dark: Warm ivory text (#F7F0EB)
 */
export const SequoiaWordmark: React.FC<{
  className?: string;
  showTagline?: boolean;
  tagline?: string;
  size?: "sm" | "md" | "lg";
}> = ({
  className = "",
  showTagline = false,
  tagline = "Local photo review",
  size = "md",
}) => {
  const titleSize =
    size === "sm" ? "text-base" : size === "lg" ? "text-2xl" : "text-lg";

  return (
    <div className={`flex flex-col ${className}`}>
      <div className="flex items-center gap-1.5 leading-none">
        <span
          className={`font-serif tracking-tight font-bold text-[#171717] dark:text-[#F7F0EB] transition-colors duration-250 ${titleSize}`}
          style={{ fontFamily: "'Playfair Display', Georgia, serif" }}
        >
          <span className="bg-gradient-to-r from-[#C98272] via-[#B96F62] to-[#171717] dark:from-[#D99588] dark:via-[#C98272] dark:to-[#F7F0EB] bg-clip-text text-transparent">
            S
          </span>
          equoia
        </span>
      </div>
      {showTagline && (
        <span className="text-[10px] text-[#8B817B] dark:text-[#91847D] font-medium tracking-wide uppercase mt-0.5 transition-colors duration-250">
          {tagline}
        </span>
      )}
    </div>
  );
};

/**
 * SequoiaLogo
 * Full brand presentation combining the official mark and wordmark.
 * Ideal for headers, hero areas, empty states, and about modals.
 */
export const SequoiaLogo: React.FC<{
  className?: string;
  orientation?: "horizontal" | "vertical";
  size?: "sm" | "md" | "lg";
  showTagline?: boolean;
}> = ({
  className = "",
  orientation = "horizontal",
  size = "md",
  showTagline = true,
}) => {
  const isVertical = orientation === "vertical";

  return (
    <div
      className={`flex ${
        isVertical
          ? "flex-col items-center text-center gap-3"
          : "items-center gap-3"
      } ${className}`}
    >
      <SequoiaMark size={size} />
      <SequoiaWordmark
        size={size}
        showTagline={showTagline}
        tagline="Capture What Lasts"
      />
    </div>
  );
};
