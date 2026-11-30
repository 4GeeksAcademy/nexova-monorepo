import Link from "next/link";

const impactStats = [
  { label: "Facturacion anual", value: "$8M" },
  { label: "Especialistas", value: "120" },
  { label: "Experiencia", value: "12+ anos" },
];

export function HeroSection() {
  return (
    <section className="mx-auto w-full max-w-5xl px-4 pb-20 pt-16 sm:px-6 sm:pt-24">
      <div>
        <p className="eyebrow mb-5">
          HR Consulting + Talent Acquisition
        </p>
        <h1 className="title max-w-3xl text-4xl sm:text-5xl">
          Equipos de alto rendimiento para empresas que necesitan escalar hoy.
        </h1>
        <p className="mt-6 max-w-2xl text-base leading-relaxed text-muted">
          En Nexova combinamos headhunting ejecutivo, outsourcing de soporte y
          formacion corporativa para que tus equipos encuentren, desarrollen y
          retengan talento con velocidad, trazabilidad y foco en resultados.
        </p>
        <div className="mt-8 flex flex-col gap-3 sm:flex-row">
          <Link
            href="/application"
            className="btn btn-primary"
          >
            Solicitar evaluacion de talento
          </Link>
          <a
            href="#contacto"
            className="btn btn-secondary"
          >
            Hablar con un consultor
          </a>
        </div>
      </div>
      <aside className="mt-16">
        <h2 className="eyebrow">Impacto real en negocio</h2>
        <dl className="mt-4 grid gap-px overflow-hidden rounded-xl border border-line bg-line sm:grid-cols-3">
          {impactStats.map((stat) => (
            <div key={stat.label} className="bg-surface p-5">
              <dt className="text-sm text-muted">{stat.label}</dt>
              <dd className="title mt-2 text-3xl">{stat.value}</dd>
            </div>
          ))}
        </dl>
      </aside>
    </section>
  );
}