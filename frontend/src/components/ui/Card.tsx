import type { ReactNode } from "react";

interface CardProps {
  title?: ReactNode;
  /** One-line explainer under the heading. */
  description?: ReactNode;
  /** Agent(s) that produced this section, shown as a small label. */
  agent?: string;
  /** At most one primary action. */
  action?: ReactNode;
  id?: string;
  className?: string;
  children: ReactNode;
}

/** The one card style. Every results section is a Card with a short heading and a one-line explainer. */
export function Card({ title, description, agent, action, id, className = "", children }: CardProps) {
  return (
    <section id={id} className={`rounded-card border border-gray-200 bg-white p-4 shadow-card sm:p-6 ${className}`}>
      {(title || action) && (
        <header className="mb-4 flex flex-wrap items-start justify-between gap-4">
          <div className="min-w-0">
            {agent && <p className="mb-1 text-xs font-semibold uppercase tracking-wide text-arroyo">{agent}</p>}
            {title && <h2 className="text-lg font-bold text-navy">{title}</h2>}
            {description && <p className="mt-1 text-sm text-gray-600">{description}</p>}
          </div>
          {action}
        </header>
      )}
      {children}
    </section>
  );
}
