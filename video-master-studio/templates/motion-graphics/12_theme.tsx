import React from "react";
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";

// ===== Design tokens (optimistic / scientific / premium) =====
export const T = {
  bg0: "#0A1018",
  bg1: "#0F1A24",
  ink: "#0B1220",
  text: "#F4F8FC",
  textMute: "#9FB2C4",
  textDim: "#647689",
  // accents
  growth: "#22D3A8", // emerald-teal = 增长/正能量
  growthSoft: "#6EE7C7",
  amber: "#FBBF24",
  amberSoft: "#FCD34D",
  red: "#F0463C",
  redSoft: "#FF7A6E",
  blue: "#5AA9FF",
  cyan: "#22D3EE",
  cyanSoft: "#67E8F9",
  green: "#34D399",
  card: "#10202C",
  cardBorder: "#21384A",
  white: "#FFFFFF",
};

export const FONT = `-apple-system, "PingFang SC", "Helvetica Neue", "Microsoft YaHei", sans-serif`;
export const FONT_NUM = `"SF Pro Display", -apple-system, "Helvetica Neue", sans-serif`;

// Avatar safe zone — top-left circle reserved for PiP talking head.
// Avatar circle: x40 y130 d300 -> keep this region clear of key content.
export const AVATAR_SAFE = { x: 40, y: 120, size: 320 };

// Full-frame background with subtle vignette + grid
export const Backdrop: React.FC<{ children?: React.ReactNode; tint?: string }> = ({
  children,
  tint = T.growth,
}) => {
  return (
    <AbsoluteFill style={{ backgroundColor: T.bg0, fontFamily: FONT }}>
      <AbsoluteFill
        style={{
          background: `radial-gradient(120% 80% at 50% 0%, ${T.bg1} 0%, ${T.bg0} 60%, #060A0F 100%)`,
        }}
      />
      {/* faint grid */}
      <AbsoluteFill
        style={{
          backgroundImage:
            "linear-gradient(rgba(255,255,255,0.025) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.025) 1px, transparent 1px)",
          backgroundSize: "72px 72px",
          opacity: 0.7,
        }}
      />
      {/* top accent glow */}
      <AbsoluteFill
        style={{
          background: `radial-gradient(60% 30% at 78% 22%, ${tint}22 0%, transparent 70%)`,
        }}
      />
      {children}
    </AbsoluteFill>
  );
};

// Small uppercase kicker chip
export const Kicker: React.FC<{ children: React.ReactNode; color?: string; style?: React.CSSProperties }> = ({
  children,
  color = T.growth,
  style,
}) => (
  <div
    style={{
      display: "inline-flex",
      alignItems: "center",
      gap: 14,
      padding: "12px 22px",
      borderRadius: 100,
      border: `2px solid ${color}55`,
      background: `${color}14`,
      color,
      fontSize: 26,
      fontWeight: 800,
      letterSpacing: 4,
      ...style,
    }}
  >
    <span style={{ width: 12, height: 12, borderRadius: 99, background: color, boxShadow: `0 0 16px ${color}` }} />
    {children}
  </div>
);

// Spring entrance helper
export const useEnter = (delay = 0, cfg = { damping: 16, mass: 0.7 }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s = spring({ frame: frame - delay, fps, config: cfg });
  return s;
};

export const fadeUp = (s: number, dist = 40): React.CSSProperties => ({
  opacity: s,
  transform: `translateY(${(1 - s) * dist}px)`,
});

// Big section title
export const Title: React.FC<{
  children: React.ReactNode;
  delay?: number;
  size?: number;
  style?: React.CSSProperties;
}> = ({ children, delay = 0, size = 78, style }) => {
  const s = useEnter(delay);
  return (
    <div
      style={{
        color: T.text,
        fontSize: size,
        fontWeight: 900,
        lineHeight: 1.15,
        letterSpacing: -1,
        ...fadeUp(s, 50),
        ...style,
      }}
    >
      {children}
    </div>
  );
};

// Outro/intro fade so overlay edges aren't hard cuts
export const useClipFade = (fadeFrames = 10) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  return interpolate(
    frame,
    [0, fadeFrames, durationInFrames - fadeFrames, durationInFrames],
    [0, 1, 1, 0],
    { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
  );
};
