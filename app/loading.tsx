export default function Loading() {
  return (
    <div className="flex flex-col gap-6" aria-label="Loading workspace" role="status">
      <div className="flex flex-col gap-3">
        <div className="h-3 w-28 animate-pulse rounded bg-muted" />
        <div className="h-9 w-72 animate-pulse rounded bg-muted" />
        <div className="h-4 w-full max-w-xl animate-pulse rounded bg-muted" />
      </div>
      <div className="grid gap-3 sm:grid-cols-3">
        {Array.from({ length: 3 }, (_, index) => <div key={index} className="h-28 animate-pulse rounded-sm border border-border bg-card" />)}
      </div>
      <div className="h-72 animate-pulse rounded-sm border border-border bg-card" />
    </div>
  )
}
