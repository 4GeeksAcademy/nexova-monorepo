"use client";

import { useSyncExternalStore } from "react";
import { THEME_KEY, type Theme } from "./theme";

const SYSTEM_DARK = "(prefers-color-scheme: dark)";

function apply(theme: Theme) {
  document.documentElement.dataset.theme = theme;
}

function stored(): string | null {
  try {
    return window.localStorage.getItem(THEME_KEY);
  } catch {
    return null;
  }
}

/** El tema vive en `<html data-theme>`; sin elección guardada, sigue al sistema. */
function subscribe(onChange: () => void) {
  const observer = new MutationObserver(onChange);
  observer.observe(document.documentElement, { attributeFilter: ["data-theme"] });
  const system = window.matchMedia(SYSTEM_DARK);
  const followSystem = () => {
    if (!stored()) apply(system.matches ? "dark" : "light");
  };
  system.addEventListener("change", followSystem);
  return () => {
    observer.disconnect();
    system.removeEventListener("change", followSystem);
  };
}

const currentTheme = (): Theme => (document.documentElement.dataset.theme === "dark" ? "dark" : "light");
const serverTheme = (): Theme => "light";

export function ThemeToggle() {
  const theme = useSyncExternalStore(subscribe, currentTheme, serverTheme);
  const next: Theme = theme === "dark" ? "light" : "dark";
  const label = next === "dark" ? "Modo oscuro" : "Modo claro";

  function toggle() {
    apply(next);
    try {
      window.localStorage.setItem(THEME_KEY, next);
    } catch {
      // Sin almacenamiento (modo privado estricto): el cambio dura lo que la página.
    }
  }

  return (
    <button
      type="button"
      onClick={toggle}
      className="btn btn-secondary fixed bottom-4 right-4 z-50 gap-2 text-xs"
    >
      <span aria-hidden="true">{next === "dark" ? "☾" : "☀"}</span>
      {label}
    </button>
  );
}
