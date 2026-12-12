import Link from 'next/link'

export default function HomePage() {
  return (
    <div className="min-h-screen flex flex-col">
      {/* Nav */}
      <nav className="border-b border-border bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60 sticky top-0 z-50">
        <div className="container-backlog flex h-16 items-center justify-between">
          <Link href="/" className="flex items-center gap-2 font-medium text-foreground">
            <span className="text-xl font-bold tracking-tight">Backlog</span>
            <span className="hidden sm:inline-block text-xs text-muted-foreground uppercase tracking-wider">AI academic copilot</span>
          </Link>
          <div className="flex items-center gap-4">
            <Link href="/auth/login" className="btn-ghost text-sm">
              Sign in
            </Link>
            <Link href="/auth/signup" className="btn-primary text-sm">
              Get started
            </Link>
          </div>
        </div>
      </nav>

      {/* Hero */}
      <main className="flex-1 flex flex-col">
        <section className="flex-1 flex items-center justify-center py-20 lg:py-32">
          <div className="container-backlog w-full max-w-4xl text-center">
            {/* Headline */}
            <h1 className="text-balance text-4xl sm:text-5xl lg:text-6xl font-bold tracking-tight text-foreground mb-6">
              Your college changes the plan.
              <br />
              <span className="text-primary">Backlog replans it.</span>
            </h1>

            {/* Subhead */}
            <p className="text-balance text-lg sm:text-xl text-muted-foreground mb-10 max-w-2xl mx-auto">
              An AI academic copilot that turns scattered syllabi, notices and past papers into a living, trustworthy semester plan — and keeps it correct when the schedule changes.
            </p>

            {/* Primary actions */}
            <div className="flex flex-col sm:flex-row items-center justify-center gap-4 mb-16">
              <Link href="/auth/signup" className="btn-primary w-full sm:w-auto text-base px-6 py-3">
                Start free — no card required
              </Link>
              <Link href="#how-it-works" className="btn-secondary w-full sm:w-auto text-base px-6 py-3">
                See how it works
              </Link>
            </div>

            {/* Trust signal */}
            <p className="text-sm text-muted-foreground/70">
              Built for Indian college students. Private by design. Your data never trains models.
            </p>
          </div>
        </section>

        {/* Signature feature strip */}
        <section id="how-it-works" className="py-20 lg:py-28 bg-muted/30 border-y border-border">
          <div className="container-backlog">
            <h2 className="sr-only">Signature features</h2>
            <dl className="grid grid-cols-1 md:grid-cols-3 gap-8 lg:gap-12">
              <div className="text-center p-6">
                <dt className="text-lg font-semibold text-foreground mb-2">Change Radar</dt>
                <dd className="text-sm text-muted-foreground leading-relaxed">
                  Paste a notice ("mid-sem moved to Friday"). Backlog detects what changed, shows a before/after diff, flags conflicts and replans on approval.
                </dd>
              </div>
              <div className="text-center p-6">
                <dt className="text-lg font-semibold text-foreground mb-2">Panic Mode</dt>
                <dd className="text-sm text-muted-foreground leading-relaxed">
                  Enter exam date, hours left and confidence per topic. Get a triage plan: must-do, if-time, skip — with reasons. Built for 4 days before the exam.
                </dd>
              </div>
              <div className="text-center p-6">
                <dt className="text-lg font-semibold text-foreground mb-2">PYQ Heatmap</dt>
                <dd className="text-sm text-muted-foreground leading-relaxed">
                  Upload previous-year papers. Backlog maps questions to syllabus topics and shows frequency and marks weightage, feeding planner priority.
                </dd>
              </div>
            </dl>
          </div>
        </section>

        {/* Workflow */}
        <section className="py-20 lg:py-28">
          <div className="container-backlog">
            <div className="text-center max-w-2xl mx-auto mb-16">
              <h2 className="text-3xl sm:text-4xl font-bold tracking-tight text-foreground mb-4">
                How Backlog works
              </h2>
              <p className="text-lg text-muted-foreground">
                From syllabus to a living plan in four steps — then stay accurate when notices arrive.
              </p>
            </div>

            <ol className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 lg:gap-8">
              <li className="relative p-6">
                <span className="absolute -top-3 left-0 text-5xl font-bold text-primary/20">01</span>
                <h3 className="text-lg font-semibold text-foreground mb-2 mt-8">Upload syllabus</h3>
                <p className="text-sm text-muted-foreground">Drag & drop a PDF. Backlog extracts subjects, units, topics and candidate dates with page citations.</p>
              </li>
              <li className="relative p-6">
                <span className="absolute -top-3 left-0 text-5xl font-bold text-primary/20">02</span>
                <h3 className="text-lg font-semibold text-foreground mb-2 mt-8">Review & confirm</h3>
                <p className="text-sm text-muted-foreground">Check the extraction. Edit anything. Only confirmed data becomes your plan.</p>
              </li>
              <li className="relative p-6">
                <span className="absolute -top-3 left-0 text-5xl font-bold text-primary/20">03</span>
                <h3 className="text-lg font-semibold text-foreground mb-2 mt-8">Generate plan</h3>
                <p className="text-sm text-muted-foreground">Set your weekly hours. Backlog builds a conflict-free weekly schedule with risk alerts.</p>
              </li>
              <li className="relative p-6">
                <span className="absolute -top-3 left-0 text-5xl font-bold text-primary/20">04</span>
                <h3 className="text-lg font-semibold text-foreground mb-2 mt-8">Stay accurate</h3>
                <p className="text-sm text-muted-foreground">Paste a notice into Change Radar. Approve the diff. Your plan replans — completed work preserved.</p>
              </li>
            </ol>
          </div>
        </section>

        {/* Assistant + Hinglish */}
        <section className="py-20 lg:py-28 bg-muted/30 border-y border-border">
          <div className="container-backlog max-w-3xl">
            <h2 className="text-3xl sm:text-4xl font-bold tracking-tight text-foreground text-center mb-6">
              Ask in Hindi. Get answers from your English notes.
            </h2>
            <p className="text-lg text-muted-foreground text-center mb-10">
              Hinglish and Hindi Q&A over your uploaded documents. Every answer cites the exact page — so you can verify, not just trust.
            </p>
            <div className="card-base p-6 md:p-8">
              <div className="space-y-4 text-sm">
                <div className="flex items-start gap-3 p-3 rounded-md bg-background border border-border">
                  <span className="text-primary font-mono text-xs">You</span>
                  <p className="text-foreground">"Array implementation ka time complexity kya hai notes mein?"</p>
                </div>
                <div className="flex items-start gap-3 p-3 rounded-md bg-background border border-border">
                  <span className="text-muted-foreground font-mono text-xs">Backlog</span>
                  <p className="text-foreground">Arrays: access O(1), search O(n), insert/delete O(n) — see page 3 of your DS syllabus <span className="text-primary font-medium">[p.3]</span></p>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* CTA */}
        <section className="py-20 lg:py-28">
          <div className="container-backlog text-center">
            <h2 className="text-3xl sm:text-4xl font-bold tracking-tight text-foreground mb-4">
              Stay backlog-free.
            </h2>
            <p className="text-lg text-muted-foreground mb-8 max-w-xl mx-auto">
              Join students who refuse to let a changed schedule derail their semester.
            </p>
            <Link href="/auth/signup" className="btn-primary text-base px-8 py-3 inline-block">
              Create your workspace
            </Link>
          </div>
        </section>
      </main>

      {/* Footer */}
      <footer className="border-t border-border bg-background py-12 lg:py-16">
        <div className="container-backlog">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-8 lg:gap-12 mb-12">
            <div className="md:col-span-2">
              <Link href="/" className="flex items-center gap-2 font-medium text-foreground mb-4 block">
                <span className="text-xl font-bold tracking-tight">Backlog</span>
              </Link>
              <p className="text-sm text-muted-foreground max-w-xs">
                Your college changes the plan. Backlog replans it.
              </p>
            </div>
            <nav>
              <h4 className="text-xs font-medium text-muted-foreground uppercase tracking-wider mb-3">Product</h4>
              <ul className="space-y-2 text-sm text-muted-foreground">
                <li><Link href="#features" className="hover:text-foreground transition-colors">Features</Link></li>
                <li><Link href="#pricing" className="hover:text-foreground transition-colors">Pricing</Link></li>
                <li><Link href="#docs" className="hover:text-foreground transition-colors">Documentation</Link></li>
              </ul>
            </nav>
            <nav>
              <h4 className="text-xs font-medium text-muted-foreground uppercase tracking-wider mb-3">Company</h4>
              <ul className="space-y-2 text-sm text-muted-foreground">
                <li><Link href="#about" className="hover:text-foreground transition-colors">About</Link></li>
                <li><Link href="#blog" className="hover:text-foreground transition-colors">Blog</Link></li>
                <li><Link href="#contact" className="hover:text-foreground transition-colors">Contact</Link></li>
              </ul>
            </nav>
          </div>
          <div className="flex flex-col sm:flex-row items-center justify-between gap-4 border-t border-border pt-8">
            <p className="text-xs text-muted-foreground">
              © 2026 Backlog. Private by design.
            </p>
            <div className="flex items-center gap-6 text-xs text-muted-foreground">
              <Link href="#privacy" className="hover:text-foreground transition-colors">Privacy</Link>
              <Link href="#terms" className="hover:text-foreground transition-colors">Terms</Link>
              <Link href="#security" className="hover:text-foreground transition-colors">Security</Link>
            </div>
          </div>
        </div>
      </footer>
    </div>
  )
}