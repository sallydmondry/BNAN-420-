import { forwardRef, type ButtonHTMLAttributes, type ReactNode } from "react";

type Variant = "primary" | "secondary" | "ghost";
type Size = "sm" | "md" | "lg";

const VARIANT: Record<Variant, string> = {
  primary: "bg-navy text-white hover:bg-tinta disabled:bg-gray-300 disabled:text-gray-600",
  secondary: "border border-gray-300 bg-white text-navy hover:bg-gray-50 disabled:text-gray-500",
  ghost: "text-navy hover:bg-navy-tint disabled:text-gray-500",
};
const SIZE: Record<Size, string> = {
  sm: "gap-1 px-3 py-1 text-sm",
  md: "gap-2 px-4 py-2 text-sm",
  lg: "gap-2 px-6 py-3 text-base",
};

export interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant;
  size?: Size;
  icon?: ReactNode;
  /** Put the icon after the label (e.g. a forward arrow). */
  iconAfter?: boolean;
}

/** The one button set: primary (one per section at most), secondary, ghost. */
export const Button = forwardRef<HTMLButtonElement, ButtonProps>(function Button(
  { variant = "secondary", size = "md", icon, iconAfter = false, className = "", children, type = "button", ...rest },
  ref,
) {
  return (
    <button
      ref={ref}
      type={type}
      className={`inline-flex items-center justify-center rounded-control font-semibold transition disabled:cursor-not-allowed ${VARIANT[variant]} ${SIZE[size]} ${className}`}
      {...rest}
    >
      {!iconAfter && icon}
      {children}
      {iconAfter && icon}
    </button>
  );
});
