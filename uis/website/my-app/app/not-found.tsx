import Link from "next/link";

export default function NotFound() {
  return (
    <main className="mx-auto max-w-xl px-6 py-20">
      <h1 className="title text-2xl">No encontramos esta página</h1>
      <p className="mt-3 text-sm leading-relaxed text-muted">
        La dirección no existe o ya no está disponible. Comprueba que esté bien escrita o vuelve al inicio.
      </p>
      <Link
        href="/"
        className="btn btn-primary mt-6"
      >
        Volver al inicio
      </Link>
    </main>
  );
}
