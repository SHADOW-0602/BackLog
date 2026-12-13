/* A built preview of the Today screen, not a browser mockup. It is one surface
 * with internal wells and hairlines, so it reads as the product rather than a
 * SaaS card stack. Sample content is deliberately ordinary: a topic, a time,
 * and a changed assessment, with no invented users, numbers or reviews. */

const WEEK = [
  { day: 'M', height: 'h-5', tone: 'bg-primary/15' },
  { day: 'T', height: 'h-8', tone: 'bg-primary/30' },
  { day: 'W', height: 'h-4', tone: 'bg-primary/15' },
  { day: 'T', height: 'h-7', tone: 'bg-primary/30' },
  { day: 'F', height: 'h-9', tone: 'bg-primary/20' },
  { day: 'S', height: 'h-3', tone: 'bg-primary/10' },
  { day: 'S', height: 'h-2', tone: 'bg-primary/10' },
]

export function ProductPreview() {
  return (
    <div
      role="img"
      aria-label="Preview of the Backlog Today screen: a study task, a changed assessment, and two items to catch up on."
      className="mx-auto w-full max-w-xl xl:ml-auto xl:mr-0"
    >
      <div className="overflow-hidden rounded-lg border border-border bg-card shadow-2">
        <div className="flex items-center justify-between border-b border-border px-4 py-3 sm:px-5">
          <span className="display text-sm font-semibold tracking-tight text-foreground">Backlog</span>
          <span className="text-xs text-muted-foreground">Today</span>
        </div>

        <div className="space-y-4 p-4 sm:p-5">
          <div className="flex items-baseline justify-between gap-3">
            <div className="min-w-0">
              <p className="text-xs text-muted-foreground">Thursday</p>
              <p className="mt-0.5 text-sm font-medium text-foreground">Your week</p>
            </div>
            <p className="shrink-0 text-xs text-muted-foreground tabular-nums">2 tasks left</p>
          </div>

          <div className="grid grid-cols-7 gap-1" aria-hidden="true">
            {WEEK.map((bar, i) => (
              <div key={`${bar.day}-${i}`} className="flex flex-col items-center gap-1.5">
                <div className="flex h-9 w-full items-end rounded-sm bg-secondary px-1">
                  <div className={`w-full rounded-sm ${bar.height} ${bar.tone}`} />
                </div>
                <span className="text-[10px] text-muted-foreground">{bar.day}</span>
              </div>
            ))}
          </div>

          <div className="rounded-md bg-secondary p-3 sm:p-4">
            <p className="text-xs text-muted-foreground">Next up</p>
            <p className="mt-1 text-sm font-medium text-foreground">Trees: traversal practice</p>
            <p className="mt-0.5 text-xs text-muted-foreground tabular-nums">45 min, Data Structures</p>
            <span className="mt-3 inline-flex h-8 items-center rounded-md bg-primary px-3 text-xs font-medium text-primary-foreground">
              Start
            </span>
          </div>

          <div className="border-l-2 border-primary bg-primary/5 px-3 py-2.5">
            <p className="text-xs font-medium text-primary">Change Radar</p>
            <p className="mt-0.5 text-xs text-muted-foreground">
              Internal assessment moved to Friday. Two study blocks moved.
            </p>
          </div>

          <div>
            <div className="flex items-baseline justify-between gap-3">
              <p className="text-xs font-medium text-foreground">Still open</p>
              <p className="text-xs text-muted-foreground tabular-nums">2 items</p>
            </div>
            <ul className="mt-2 divide-y divide-border">
              <li className="flex items-center justify-between gap-3 py-2.5">
                <span className="min-w-0 truncate text-xs text-foreground">DBMS, normalisation</span>
                <span className="shrink-0 text-xs text-muted-foreground tabular-nums">18 min</span>
              </li>
              <li className="flex items-center justify-between gap-3 py-2.5">
                <span className="min-w-0 truncate text-xs text-foreground">OS, deadlock notes</span>
                <span className="shrink-0 text-xs text-muted-foreground tabular-nums">25 min</span>
              </li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  )
}
