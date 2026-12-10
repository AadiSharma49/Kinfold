import Link from "next/link";
import { Wordmark } from "@/components/logo";
import { MobileNav } from "@/components/mobile-nav";
import { ThemeToggle } from "@/components/theme-toggle";
import { SoundToggle } from "@/components/sound-toggle";

const navLinks = [
  { href: "/duels", label: "Duels" },
  { href: "/listings", label: "Bring a bug" },
  { href: "/leaderboard", label: "Leaderboard" },
  { href: "/data", label: "Data" },
  { href: "/dashboard", label: "Dashboard" },
  { href: "/how-it-works", label: "How it works" },
  { href: "/roadmap", label: "Roadmap" },
  { href: "https://github.com/AadiSharma49/Kinfold", label: "GitHub" },
];

export function Header() {
  return (
    <header className="sticky top-0 z-30 border-b border-border bg-background/85 backdrop-blur-md supports-[backdrop-filter]:bg-background/70">
      <div className="content-width relative flex h-16 items-center justify-between">
        <Link href="/" className="shrink-0">
          <Wordmark />
        </Link>
        <nav aria-label="Primary" className="flex items-center gap-3 sm:gap-6">
          <ul className="hidden items-center gap-6 sm:flex">
            {navLinks.map((link) => (
              <li key={link.href}>
                <Link
                  href={link.href}
                  className="text-sm text-muted-foreground transition-colors hover:text-foreground"
                >
                  {link.label}
                </Link>
              </li>
            ))}
          </ul>
          <div className="flex items-center gap-2">
            <SoundToggle />
            <ThemeToggle />
          </div>
          <Link
            href="/#waitlist"
            className="rounded-md bg-accent px-4 py-2 text-sm font-medium text-accent-foreground transition-opacity hover:opacity-90"
          >
            Join waitlist
          </Link>
          <MobileNav links={navLinks} />
        </nav>
      </div>
    </header>
  );
}
