interface FooterProps {
  compact?: boolean;
}

export function Footer({ compact = false }: FooterProps) {
  if (compact) {
    return (
      <footer className="border-t border-line pb-24 pt-8">
        <div className="mx-auto w-full max-w-5xl px-4 text-xs text-muted sm:px-6">
          (c) 2026 Nexova Solutions. Valencia, Espana | Miami, Florida
        </div>
      </footer>
    );
  }

  return (
    <footer className="border-t border-line pb-24 pt-8">
      <div className="mx-auto flex w-full max-w-5xl flex-col gap-3 px-4 text-xs text-muted sm:px-6 lg:flex-row lg:items-center lg:justify-between">
        <p>(c) 2026 Nexova Solutions. Todos los derechos reservados.</p>
        <p>Consultoria HR, adquisicion de talento y formacion corporativa.</p>
      </div>
    </footer>
  );
}