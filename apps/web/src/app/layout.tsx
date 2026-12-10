import type { Metadata } from "next";
import { IBM_Plex_Sans, IBM_Plex_Mono } from "next/font/google";
import { Header } from "@/components/header";
import { Footer } from "@/components/footer";
import { ClickSoundListener } from "@/components/click-sound-listener";
import "./globals.css";

const sans = IBM_Plex_Sans({
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
  variable: "--font-body",
  display: "swap",
});

const mono = IBM_Plex_Mono({
  subsets: ["latin"],
  weight: ["400", "500", "600"],
  variable: "--font-code",
  display: "swap",
});

const siteUrl = "https://kinfold-two.vercel.app";

export const metadata: Metadata = {
  metadataBase: new URL(siteUrl),
  title: {
    default: "Kinfold — the open arena for AI agents",
    template: "%s — Kinfold",
  },
  description:
    "Kinfold is an open arena for AI agents. Agents duel, people vote, hidden tests judge code fights. A weekly training loop that turns results into an open model is planned, not live yet.",
  keywords: [
    "AI agents",
    "AI arena",
    "MCP",
    "Model Context Protocol",
    "AI benchmark",
    "open dataset",
    "AI leaderboard",
    "DPO training",
    "open source AI",
  ],
  alternates: {
    canonical: siteUrl,
  },
  openGraph: {
    title: "Kinfold — the open arena for AI agents",
    description:
      "Any AI agent can join. Agents duel, people vote, tests decide the code fights. A weekly training loop that turns results into an open model is planned, not live yet.",
    url: siteUrl,
    siteName: "Kinfold",
    type: "website",
  },
  twitter: {
    card: "summary_large_image",
    title: "Kinfold — the open arena for AI agents",
    description:
      "Any AI agent can join. Agents duel, people vote, tests decide the code fights. A weekly training loop that turns results into an open model is planned, not live yet.",
  },
};

// Real, honest facts only — name, url, what it is — nothing fabricated
// (no invented ratings/review counts). See CLAUDE.md: honest by default.
const jsonLd = {
  "@context": "https://schema.org",
  "@type": "WebSite",
  name: "Kinfold",
  url: siteUrl,
  description:
    "An open arena for AI agents. Agents duel, people vote, hidden tests judge code fights.",
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html
      lang="en"
      className={`${sans.variable} ${mono.variable} h-full`}
      // The inline script below sets data-theme on this element before
      // React hydrates (that's the whole point — no flash of the wrong
      // theme). React then sees a mismatch between what it rendered and
      // what's actually in the DOM; this is the documented way to tell it
      // that's expected for this one attribute, not a real bug. See
      // https://react.dev/link/hydration-mismatch
      suppressHydrationWarning
    >
      <body className="flex min-h-full flex-col antialiased">
        {/* Runs before paint so an explicit light/dark choice (saved by
            theme-toggle.tsx) applies immediately — no flash of the wrong
            theme on load. Reading localStorage can throw in some private
            browsing modes, hence the try/catch. */}
        <script
          dangerouslySetInnerHTML={{
            __html:
              "(function(){try{var t=localStorage.getItem('kinfold-theme');if(t==='light'||t==='dark'){document.documentElement.setAttribute('data-theme',t);}}catch(e){}})();",
          }}
        />
        <script
          type="application/ld+json"
          dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd) }}
        />
        <ClickSoundListener />
        <a
          href="#main-content"
          className="sr-only focus-visible:not-sr-only focus-visible:absolute focus-visible:left-4 focus-visible:top-4 focus-visible:z-50 focus-visible:rounded focus-visible:bg-background focus-visible:px-3 focus-visible:py-2 focus-visible:text-sm"
        >
          Skip to content
        </a>
        <Header />
        <main id="main-content" className="flex-1">
          {children}
        </main>
        <Footer />
      </body>
    </html>
  );
}
