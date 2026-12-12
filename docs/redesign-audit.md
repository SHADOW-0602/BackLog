# Redesign decisions (post-audit)

Resolves the four blockers from `redesign-audit.md` §7.

## D1 — Naming
The pending-items screen is **"Catch up"**. **Backlog stays the product name**, tied to its meaning in Indian colleges — a failed subject you have to clear later. Renaming the screen avoids the product and one of its screens competing for the same word.

## D2 — Real features only; Groups dropped
**Groups is out of scope.** It is P2/post-MVP in the project's own 48-hour plan, requires new schema and sync logic, and cannot be honestly shippable in a frontend redesign pass. It is not in the nav and not in the shell as a stub. Noted as a follow-up in `docs/redesign-notes.md`.

**Focus is in scope as a real feature**, which means a small backend addition rather than a client-only toy: a `focus_sessions` table and two endpoints. Without persistence, progress in a timer is not a feature. This is the one place the brief's "frontend only" rule is overridden, because D2 requires the screen to actually work.

## D3 — World choice is device-only
`localStorage`, applied before first paint. Account sync would need a migration plus an endpoint on `profiles`, which the redesign brief excludes. Follow-up, not this pass.

## D4 — Token migration by alias
Existing semantic names (`--color-background`, `--color-primary`, …) remain the source of truth during migration and are re-bound per World. Every one of the 13 existing pages keeps rendering unchanged. The new tokens from §4.1 sit alongside them; the ~20 raw palette values are replaced with the new names as each file is touched.

## Scope of this pass
| Screen | Status |
|---|---|
| Today | Reskin of /dashboard — real, existing data |
| Catch up | Real, built from incomplete `study_tasks` / `topics` |
| Plan | Existing planner, reskin |
| Focus | New + real, small backend addition (D2) |
| Settings | Existing, plus World picker |
| Groups | **Dropped** (D2) |