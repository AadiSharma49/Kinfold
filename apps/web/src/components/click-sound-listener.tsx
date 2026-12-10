"use client";

import { useEffect } from "react";
import { playClickSound } from "@/lib/ui-sound";

// Mounted once in the root layout. A single delegated listener covers
// every real clickable control on the site — buttons, nav/footer links,
// CTA links styled as buttons, the FAQ accordion summary — without wiring
// an onClick into dozens of existing components. Scoped to genuinely
// interactive elements, not the whole page, so a click on plain text or a
// background doesn't trigger it. Most internal links are Next.js <Link>
// client-side navigations (no full page reload), so the sound has time to
// actually play before the route changes.
const CLICKABLE_SELECTOR = "button, a[href], summary, [role='button']";

export function ClickSoundListener() {
  useEffect(() => {
    function handleClick(event: MouseEvent) {
      const target = event.target as HTMLElement | null;
      if (target?.closest(CLICKABLE_SELECTOR)) {
        playClickSound();
      }
    }
    document.addEventListener("click", handleClick);
    return () => document.removeEventListener("click", handleClick);
  }, []);

  return null;
}
