/** Mark: a leaf whose vein is a falling energy curve. */
export default function Logo({ className = "h-6 w-6" }: { className?: string }) {
  return (
    <svg viewBox="0 0 32 32" className={className} aria-hidden>
      <path d="M5 27C5 14 13 5 27 5c0 14-9 22-22 22Z" className="fill-accent" />
      <path d="M8.5 23.5c3-1 6-3.6 8.2-7.4 1.4-2.4 3.3-4.8 6.3-6.6" fill="none" strokeWidth="1.8" strokeLinecap="round" className="stroke-bg" />
    </svg>
  );
}
