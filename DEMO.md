# Demo script — 3 minutes

**The one thing this demo proves:** *a planner that survives the college changing the schedule.*

Open [backlog-tawny.vercel.app](https://backlog-tawny.vercel.app) and sign in on a fresh account before you start. Have the notice text and the 3 PDFs ready in a scratch file so nothing waits on a file picker mid-demo.

---

## 0:00 — The problem (20s)

> "In an Indian college, a *backlog* is a failed subject you have to clear later. Every planner assumes your syllabus is fixed. It isn't — the college issues a notice, mid-sem moves, and your plan is fiction. You're one missed change away from a backlog."

**On screen:** the landing page.

> "Backlog treats the semester as living evidence, and re-derives the plan every time something changes."

---

## 0:20 — Syllabus to plan (40s)

**Drag the CS201 syllabus PDF onto /documents.**

> "It uploads, and Backlog pulls out the subject, three units, twelve topics — each one tagged with the page it came from."

Point at the page numbers. Let the extraction land, then **Confirm**.

> "It's saved as unconfirmed until I approve it. Only what I approve becomes the plan."

**Generate the weekly plan** on /planner.

> "A weekly schedule built from the availability I actually have — no overlaps, and it respects the exam dates."

---

## 1:00 — Ask it in Hinglish (30s)

Go to /assistant and type:

> **"Round robin scheduling kya hai?"**

> "I asked in Hinglish about my English notes. It answers in Hinglish — and cites the exact page."

Point at the citation. If it says it can't find something, use that instead — that's the honest behaviour worth showing.

---

## 1:30 — The Change Radar moment (50s) — this is the demo

Go to /change-radar, paste:

> "The mid-semester examination for CS201 Data Structures has been rescheduled from 22 December to 29 December 2026."

**Parse the notice.**

> "It found the change, and matched it to the exam actually in my plan. Here's the diff: 22 December to the 29th — four days later than I planned for. That's a clash with the sessions I'd scheduled."

**Approve.**

> "The event moves, the log records it, and the plan regenerates around it."

Show the planner with the moved exam and the shifted sessions.

> "Nothing was auto-applied. I approved every change."

---

## 2:20 — Panic Mode (25s)

Go to /panic-mode with an exam in three days.

> "Three days left, sixteen hours. Confidence per topic — this one I'm lost on, this one I'm shaky."

**Triage.**

> "Must-do, if-time, skip. Every skip says why. Must-do never exceeds the hours I actually have."

> "And previous-year papers feed the weights — topics worth 20 marks in past papers get prioritised."

---

## 2:45 — Architecture (10s)

> "Next.js on Vercel. FastAPI on Render. Postgres with row-level security on Supabase, so a bug in a route can't leak another student's rows. NVIDIA NIM behind a single provider interface, so the model is swappable."

> "Sixty-nine tests, the whole journey verified against production. Your college changes the plan. Backlog replans it. Stay backlog-free."

---

## Pre-flight checklist

- [ ] Fresh account signed in, dashboard loads
- [ ] Three PDFs in a scratch path: CS201 syllabus, CS301 syllabus, one past paper
- [ ] Notice text ready to paste, not typed
- [ ] Panic Mode ready with 3 days / ~16 hours
- [ ] Second browser tab open on /planner for the Change Radar payoff
- [ ] Run through once at full speed before recording — extraction takes ~10s live

## If something breaks on camera

| Fails | Say instead |
|---|---|
| Extraction is slow | "That's the live model call — it's doing the parse now." |
| Assistant finds nothing | "That's the honest answer — it's not in those notes. Watch it cite a page when it *does* find it." |
| Change Radar says "no match" | "It wouldn't guess. It's telling me it couldn't tie the notice to an event with confidence — so I don't get a wrong plan." |
| First request is slow | "The free instance was asleep — it's waking up." |

The **Change Radar approve** and the **Panic Mode skip reasons** are the two moments that carry the pitch. Everything else is supporting evidence.