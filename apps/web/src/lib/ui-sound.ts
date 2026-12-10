"use client";

// A real click sound file, provided locally by the owner
// (public/sounds/click.mp3 — gitignored, not committed). Off by default
// is deliberately NOT the choice here: sound was explicitly asked for, so
// it defaults on, with an explicit mute control (see sound-toggle.tsx)
// for anyone who'd rather not have it.

const STORAGE_KEY = "kinfold-sound";
const CLICK_SOUND_SRC = "/sounds/click.mp3";
const CLICK_SOUND_VOLUME = 0.45;

let clickAudio: HTMLAudioElement | null = null;

function getClickAudio(): HTMLAudioElement | null {
  if (typeof window === "undefined") return null;
  if (!clickAudio) {
    clickAudio = new Audio(CLICK_SOUND_SRC);
    clickAudio.volume = CLICK_SOUND_VOLUME;
    clickAudio.preload = "auto";
  }
  return clickAudio;
}

export function isSoundEnabled(): boolean {
  if (typeof window === "undefined") return true;
  try {
    return window.localStorage.getItem(STORAGE_KEY) !== "off";
  } catch {
    return true;
  }
}

export function setSoundEnabled(enabled: boolean): void {
  try {
    window.localStorage.setItem(STORAGE_KEY, enabled ? "on" : "off");
  } catch {
    // Private browsing / storage blocked — the preference just won't
    // persist across reloads, not worth surfacing an error for.
  }
}

export function playClickSound(): void {
  if (!isSoundEnabled()) return;
  const audio = getClickAudio();
  if (!audio) return;

  // Restart from the top so rapid clicks each get the full click, rather
  // than queuing/overlapping unpredictably.
  audio.currentTime = 0;
  void audio.play().catch(() => {
    // A browser can still refuse playback (no user gesture yet on this
    // exact element, audio blocked entirely, etc.) — the next real click
    // tries again, nothing to surface as an error here.
  });
}
