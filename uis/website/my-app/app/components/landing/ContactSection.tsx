import Link from "next/link";

export function ContactSection() {
  return (
    <section id="contacto" className="mx-auto w-full max-w-5xl px-4 py-16 sm:px-6 sm:py-20">
      <div className="rounded-xl border border-accent/30 bg-accent-soft p-6 sm:p-10">
        <h2 className="title text-2xl sm:text-3xl">
          Listo para fortalecer tu estrategia de talento?
        </h2>
        <p className="mt-4 max-w-2xl text-sm leading-relaxed text-muted">
          Hablemos de tus retos de contratacion, formacion y soporte. Nuestro equipo
          disena un plan a medida para tu empresa.
        </p>
        <div className="mt-8 grid gap-4 break-words text-sm sm:grid-cols-2">
          <p>
            <strong>Email:</strong> hola@nexovasolutions.com
          </p>
          <p>
            <strong>Telefono:</strong> +34 960 000 000
          </p>
          <p>
            <strong>Sede principal:</strong> Valencia, Espana
          </p>
          <p>
            <strong>Oficina de expansion:</strong> Miami, Florida
          </p>
        </div>
        <Link
          href="/application"
          className="btn btn-primary mt-8"
        >
          Completar solicitud
        </Link>
      </div>
    </section>
  );
}