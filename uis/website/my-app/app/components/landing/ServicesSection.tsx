const services = [
  {
    title: "Headhunting de mandos y directivos",
    description:
      "Aceleramos el time-to-hire con un enfoque consultivo, evaluacion estructurada y trazabilidad de cada etapa del proceso.",
  },
  {
    title: "Outsourcing de soporte al cliente",
    description:
      "Formamos y operamos equipos dedicados multicanal para que mantengas tus SLA y mejores la experiencia de tus clientes.",
  },
  {
    title: "Formacion corporativa en liderazgo",
    description:
      "Programas para desarrollar competencias de liderazgo, comunicacion y gestion de equipos con enfoque aplicable al negocio.",
  },
];

export function ServicesSection() {
  return (
    <section id="servicios" className="border-t border-line py-16 sm:py-20">
      <div className="mx-auto w-full max-w-5xl px-4 sm:px-6">
        <h2 className="title text-2xl sm:text-3xl">
          Nuestros servicios principales
        </h2>
        <p className="mt-4 max-w-2xl text-sm leading-relaxed text-muted">
          Disenamos soluciones integrales para medianas empresas de tecnologia,
          retail y servicios financieros que necesitan externalizar y optimizar
          su gestion de talento.
        </p>
        <div className="mt-10 grid gap-4 md:grid-cols-3">
          {services.map((service) => (
            <article
              key={service.title}
              className="card"
            >
              <h3 className="text-base font-semibold">{service.title}</h3>
              <p className="mt-3 text-sm leading-relaxed text-muted">{service.description}</p>
            </article>
          ))}
        </div>
      </div>
    </section>
  );
}