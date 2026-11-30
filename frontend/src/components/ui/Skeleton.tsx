/** Loading placeholder block. */
export function Skeleton({ className = "h-4 w-full" }: { className?: string }) {
  return <span aria-hidden className={`block animate-pulse rounded-control bg-gray-200 ${className}`} />;
}
