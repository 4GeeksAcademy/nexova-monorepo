export type Theme = "light" | "dark";

export const THEME_KEY = "nexova_theme";

/** Se ejecuta en `<head>`, antes del primer pintado, para que no parpadee el tema contrario. */
export const THEME_SCRIPT = `(function(){var t;try{t=localStorage.getItem("${THEME_KEY}")}catch(e){}if(t!=="light"&&t!=="dark"){t=window.matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light"}document.documentElement.setAttribute("data-theme",t)})()`;
