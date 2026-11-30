import type { ReactNode } from "react";

type Tone = "neutral" | "blue" | "red" | "arroyo" | "outline";
const TONE: Record<Tone, string> = {
  neutral: "bg-gray-100 text-gray-700",
  blue: "bg-navy-tint text-navy",
  red: "bg-red-tint text-red",
  arroyo: "bg-arroyo-tint text-azurite",
  outline: "border border-dashed border-gray-400 bg-gray-50 text-gray-700",
};

/** The one chip style. */
export function Chip({
  tone = "neutral",
  icon,
  title,
  children,
}: {
  tone?: Tone;
  icon?: ReactNode;
  title?: string;
  children: ReactNode;
}) {
  return (
    <span
      title={title}
      className={`inline-flex items-center gap-1 rounded-full px-2 py-1 text-xs font-medium ${TONE[tone]}`}
    >
      {icon}
      {children}
    </span>
  );
}
