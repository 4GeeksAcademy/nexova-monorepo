import Link from "next/link";

const navItems = [
  { href: "#servicios", label: "Servicios" },
  { href: "#diferenciales", label: "Diferenciales" },
  { href: "#proceso", label: "Proceso" },
  { href: "#contacto", label: "Contacto" },
];

export function LandingHeader() {
  return (
    <header className="sticky top-0 z-50 border-b border-line bg-background/90 backdrop-blur">
      <nav
        className="mx-auto flex w-full max-w-5xl flex-wrap items-center justify-between gap-x-6 gap-y-3 px-4 py-4 sm:px-6"
        aria-label="Principal"
      >
        <a href="#inicio" className="flex items-center gap-3" aria-label="Nexova Solutions inicio">
          <span className="title inline-flex h-9 w-9 items-center justify-center rounded-md bg-foreground text-sm text-background">
            NS
          </span>
          <span className="title text-lg">Nexova Solutions</span>
        </a>
        <ul className="order-last flex w-full gap-1 overflow-x-auto text-sm text-muted lg:order-none lg:w-auto">
          {navItems.map((item) => (
            <li key={item.href}>
              <a href={item.href} className="block rounded-md px-3 py-1.5 transition-colors hover:bg-hover hover:text-foreground">
                {item.label}
              </a>
            </li>
          ))}
        </ul>
        <div className="flex flex-wrap items-center gap-4">
          <Link href="/candidate/login" className="link text-sm">
            Portal de candidatos
          </Link>
          <Link
            href="/application"
            className="btn btn-primary"
          >
            Postularme
          </Link>
        </div>
      </nav>
    </header>
  );
}