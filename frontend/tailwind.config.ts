import type { Config } from "tailwindcss";
import { brand, neutral, offerColor, tint } from "./src/lib/tokens";

/**
 * Brand tokens come from src/lib/tokens.ts (single source). Only the brand palette + cool-gray neutrals exist here,
 * so a green/yellow/orange/purple class cannot be written. Spacing uses Tailwind's 4px scale (whole steps only).
 */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    colors: {
      transparent: "transparent",
      current: "currentColor",
      white: neutral[0],
      gray: neutral,
      navy: { DEFAULT: brand.arizonaBlue, tint: tint.blue },
      red: { DEFAULT: brand.arizonaRed, tint: tint.red, dark: brand.sonoran, bright: brand.bougainvillea },
      arroyo: { DEFAULT: brand.arroyo, tint: tint.arroyo },
      azurite: brand.azurite,
      tinta: brand.tinta,
      rain: brand.rain,
      offer: offerColor,
    },
    fontFamily: {
      sans: [
        "Inter Variable",
        "Inter",
        "ui-sans-serif",
        "system-ui",
        "-apple-system",
        "Segoe UI",
        "Roboto",
        "Arial",
        "sans-serif",
      ],
    },
    fontSize: {
      xs: ["0.75rem", { lineHeight: "1rem" }],
      sm: ["0.875rem", { lineHeight: "1.25rem" }],
      base: ["1rem", { lineHeight: "1.5rem" }],
      lg: ["1.125rem", { lineHeight: "1.75rem" }],
      xl: ["1.25rem", { lineHeight: "1.75rem" }],
      "2xl": ["1.5rem", { lineHeight: "2rem" }],
      "3xl": ["1.875rem", { lineHeight: "2.25rem" }],
      "4xl": ["2.25rem", { lineHeight: "2.5rem" }],
    },
    extend: {
      maxWidth: { content: "72rem" },
      borderRadius: { card: "1rem", control: "0.5rem" },
      boxShadow: { card: "0 1px 2px rgba(3,19,46,.06), 0 4px 16px rgba(3,19,46,.06)" },
    },
  },
  plugins: [],
} satisfies Config;
