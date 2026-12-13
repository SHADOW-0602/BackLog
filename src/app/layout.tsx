import type { Metadata, Viewport } from 'next'
import { Figtree, IM_Fell_English, Pirata_One, JetBrains_Mono } from 'next/font/google'
import './globals.css'
import '../../theme/tokens.css'
import { ThemeProvider } from '@/lib/theme'

/* One expressive display face per World. Body is Figtree everywhere — the brief
 * requires a highly readable body face, and the displays are headings-only. */
const figtree = Figtree({
  subsets: ['latin'],
  variable: '--font-figtree',
  display: 'swap',
})

const imFell = IM_Fell_English({
  subsets: ['latin'],
  variable: '--font-im-fell',
  weight: '400',
  display: 'swap',
})

const pirataOne = Pirata_One({
  subsets: ['latin'],
  variable: '--font-pirata',
  weight: '400',
  display: 'swap',
})

const jetbrains = JetBrains_Mono({
  subsets: ['latin'],
  variable: '--font-mono-default',
  display: 'swap',
})

export const metadata: Metadata = {
  title: 'Backlog — Your semester changes. Your plan keeps up.',
  description:
    'An AI academic copilot for Indian college students. Upload your syllabus, sort your papers, and get a plan that keeps up when classes and notices change.',
  openGraph: {
    title: 'Backlog — Your semester changes. Your plan keeps up.',
    description:
      'An academic copilot for Indian college students. A plan that keeps up with classes, notices and changed dates.',
    type: 'website',
  },
}

export const viewport: Viewport = {
  themeColor: [
    { media: '(prefers-color-scheme: light)', color: '#f7f7fa' },
    { media: '(prefers-color-scheme: dark)', color: '#0f1115' },
  ],
}

/* Applied before first paint so there is no flash of the wrong World or mode
 * (brief §8). Reads the same localStorage key ThemeProvider uses. */
const themeInitScript = `(function(){try{var raw=localStorage.getItem('backlog-theme');var w='campus',m=window.matchMedia&&window.matchMedia('(prefers-color-scheme:dark)').matches?'dark':'light';if(raw){var p=JSON.parse(raw);if(p.world)w=p.world;if(p.mode)m=p.mode}var r=document.documentElement;r.setAttribute('data-world',w);r.setAttribute('data-mode',m);}catch(e){document.documentElement.setAttribute('data-world','campus');document.documentElement.setAttribute('data-mode','light')}})();`

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html
      lang="en"
      data-world="campus"
      data-mode="light"
      className={`${figtree.variable} ${imFell.variable} ${pirataOne.variable} ${jetbrains.variable}`}
      suppressHydrationWarning
    >
      <head>
        <script dangerouslySetInnerHTML={{ __html: themeInitScript }} />
      </head>
      <body className="min-h-screen bg-background font-sans antialiased">
        <ThemeProvider>{children}</ThemeProvider>
      </body>
    </html>
  )
}