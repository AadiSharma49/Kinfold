"use client";

import { useEffect, useState } from "react";
import { Monitor, Moon, Sun } from "lucide-react";

type ThemePref = "light" | "dark" | "system";

const STORAGE_KEY = "kinfold-theme";

function applyTheme(pref: ThemePref) {
  const root = document.documentElement;
  if (pref === "system") {
    root.removeAttribute("data-theme");
  } else {
    root.setAttribute("data-theme", pref);
  }
}

const NEXT: Record<ThemePref, ThemePref> = {
  system: "light",
  light: "dark",
  dark: "system",
};

const ICON = { light: Sun, dark: Moon, system: Monitor };
const LABEL = { light: "Light theme", dark: "Dark theme", system: "System theme" };

export function ThemeToggle() {
  const [pref, setPref] = useState<ThemePref>("system");

  useEffect(() => {
    const stored = window.localStorage.getItem(STORAGE_KEY);
    if (stored === "light" || stored === "dark" || stored === "system") {
      // eslint-disable-next-line react-hooks/set-state-in-effect
      setPref(stored);
    }
  }, []);

  function cycle() {
    const next = NEXT[pref];
    setPref(next);
    window.localStorage.setItem(STORAGE_KEY, next);
    applyTheme(next);
  }

  const Icon = ICON[pref];

  return (
    <button
      type="button"
      onClick={cycle}
      aria-label={`${LABEL[pref]}. Click to switch.`}
      title={LABEL[pref]}
      className="flex h-9 w-9 items-center justify-center rounded-md border border-border text-foreground transition-colors hover:bg-muted"
    >
      <Icon className="h-4 w-4" aria-hidden="true" />
    </button>
  );
}
