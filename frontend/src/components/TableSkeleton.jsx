export default function TableSkeleton({ rows = 6 }) {
  return (
    <div className="space-y-3 p-4" aria-label="Loading">
      {Array.from({ length: rows }).map((_, i) => (
        <div key={i} className="h-5 animate-pulse rounded bg-edge" />
      ))}
    </div>
  );
}
