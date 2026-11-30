/**
 * TrueOffer design tokens: the ONE place colors live. tailwind.config.ts imports this file, and the only other
 * consumer is the chart (Recharts needs raw values). Brand palette + cool-gray neutrals only.
 * Rain is for text/icons on dark backgrounds only.
 */
export const brand = {
  arizonaRed: "#AB0520",
  arizonaBlue: "#0C234B",
  tinta: "#03132E",
  azurite: "#1E5288",
  arroyo: "#106AB1",
  rain: "#81CEEB",
  sonoran: "#850000",
  bougainvillea: "#C62840",
} as const;

/** Cool-gray neutrals (Tailwind gray scale). */
export const neutral = {
  0: "#FFFFFF",
  50: "#F9FAFB",
  100: "#F3F4F6",
  200: "#E5E7EB",
  300: "#D1D5DB",
  400: "#9CA3AF",
  500: "#6B7280",
  600: "#4B5563",
  700: "#374151",
  800: "#1F2937",
  900: "#111827",
} as const;

/** Tints used for subtle backgrounds behind brand-colored text (all pass WCAG AA with their brand color). */
export const tint = {
  blue: "#EEF1F6",
  red: "#FBECEE",
  arroyo: "#EAF3FA",
} as const;

export type OfferId = "A" | "B" | "C";

/** Offer series colors: A = Arizona Blue, B = Arizona Red, C = Arroyo Blue. */
export const offerColor: Record<OfferId, string> = { A: brand.arizonaBlue, B: brand.arizonaRed, C: brand.arroyo };

/** Money chart: gray = money going out, the offer's own color = money left over. */
export const chartColor = {
  taxes: neutral[600],
  pretax: neutral[400],
  rent: neutral[800],
  living: neutral[500],
  fixed: neutral[700],
  grid: neutral[200],
  axis: neutral[600],
} as const;
