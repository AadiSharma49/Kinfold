"use client";

import { useEffect } from "react";
import { playClickSound } from "@/lib/ui-sound";

// Mounted once in the root layout. A single delegated listener covers
// every real <button> on the site (dashboard actions, the FAQ items are
// <details> so they're naturally excluded, form submits, the toggles
// below) without wiring an onClick into dozens of existing components.
// Deliberately scoped to <button>, not <a> — a click sound right before a
// full page navigation would mostly get cut off anyway.
export function ClickSoundListener() {
  useEffect(() => {
    function handleClick(event: MouseEvent) {
      const target = event.target as HTMLElement | null;
      if (target?.closest("button")) {
        playClickSound();
      }
    }
    document.addEventListener("click", handleClick);
    return () => document.removeEventListener("click", handleClick);
  }, []);

  return null;
}
