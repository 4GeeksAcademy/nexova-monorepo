type BackgroundVariant = "landing" | "application";

interface BackgroundDecorProps {
  variant: BackgroundVariant;
}

/** Trama de puntos tenue, a juego con la tipografía pixel, que se desvanece hacia abajo. */
export function BackgroundDecor({ variant }: BackgroundDecorProps) {
  const height = variant === "landing" ? "h-[36rem]" : "h-80";
  return (
    <div
      className={`pointer-events-none absolute inset-x-0 top-0 -z-10 ${height} bg-[radial-gradient(var(--line-strong)_1px,transparent_1px)] [background-size:16px_16px] opacity-40 [mask-image:linear-gradient(to_bottom,black,transparent)]`}
      aria-hidden="true"
    />
  );
}
