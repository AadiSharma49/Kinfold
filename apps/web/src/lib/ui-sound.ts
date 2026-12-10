"use client";

// A short, soft click synthesized with the Web Audio API — no external
// audio file to source, license, or ship as a binary asset. Off by
// default is deliberately NOT the choice here: the owner asked for sound
// feedback on buttons, so it defaults on, with an explicit mute control
// (see sound-toggle.tsx) for anyone who'd rather not have it.

const STORAGE_KEY = "kinfold-sound";

let audioContext: AudioContext | null = null;

function getAudioContext(): AudioContext | null {
  if (typeof window === "undefined") return null;
  if (audioContext) return audioContext;
  const Ctor = window.AudioContext ?? (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
  if (!Ctor) return null;
  audioContext = new Ctor();
  return audioContext;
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

function fireClickTone(ctx: AudioContext): void {
  const now = ctx.currentTime;
  const oscillator = ctx.createOscillator();
  const gain = ctx.createGain();

  oscillator.type = "sine";
  oscillator.frequency.setValueAtTime(680, now);
  oscillator.frequency.exponentialRampToValueAtTime(300, now + 0.06);

  gain.gain.setValueAtTime(0.0001, now);
  gain.gain.exponentialRampToValueAtTime(0.05, now + 0.006);
  gain.gain.exponentialRampToValueAtTime(0.0001, now + 0.08);

  oscillator.connect(gain);
  gain.connect(ctx.destination);
  oscillator.start(now);
  oscillator.stop(now + 0.09);
}

export function playClickSound(): void {
  if (!isSoundEnabled()) return;
  const ctx = getAudioContext();
  if (!ctx) return;

  // A freshly-created or backgrounded AudioContext can start "suspended"
  // depending on the browser. resume() is async — scheduling the tone
  // before it actually resolves can silently produce no sound at all, so
  // wait for it instead of firing immediately.
  if (ctx.state === "suspended") {
    ctx.resume().then(() => fireClickTone(ctx)).catch(() => {});
  } else {
    fireClickTone(ctx);
  }
}
