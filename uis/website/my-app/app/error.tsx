"use client";

import Link from "next/link";

/** Error inesperado al pintar una pantalla: mensaje legible y una salida clara. */
export default function Error({ retry }: { error: unknown; retry: () => void }) {
  return (
    <main role="alert" className="mx-auto max-w-xl px-6 py-20">
      <h1 className="title text-2xl">Algo ha ido mal al mostrar esta página</h1>
      <p className="mt-3 text-sm leading-relaxed text-muted">
        Ha ocurrido un error inesperado. Puedes volver a intentarlo o regresar al inicio. Si el problema continúa,
        contacta con el equipo de soporte de Nexova.
      </p>
      <div className="mt-6 flex flex-wrap items-center gap-4">
        <button
          type="button"
          onClick={() => retry()}
          className="btn btn-secondary"
        >
          Reintentar
        </button>
        <Link href="/" className="link text-sm">
          Volver al inicio
        </Link>
      </div>
    </main>
  );
}
