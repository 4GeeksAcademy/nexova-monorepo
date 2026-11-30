const differentials = [
  {
    title: "Experiencia sectorial",
    description:
      "Conocimiento profundo de tecnologia, retail y servicios financieros.",
  },
  {
    title: "Metodologia medible",
    description: "Procesos con KPIs claros para seleccion, soporte y formacion.",
  },
  {
    title: "Escalabilidad operativa",
    description:
      "Capacidad para ampliar equipos y cobertura sin perder calidad.",
  },
  {
    title: "Cultura de partnership",
    description:
      "Trabajamos como extension de tu equipo para lograr objetivos compartidos.",
  },
];

export function DifferentialsSection() {
  return (
    <section
      id="diferenciales"
      className="border-t border-line py-16 sm:py-20"
    >
      <div className="mx-auto w-full max-w-5xl px-4 sm:px-6">
        <h2 className="title text-2xl sm:text-3xl">
          Por que elegir Nexova
        </h2>
        <div className="mt-10 grid gap-8 sm:grid-cols-2">
          {differentials.map((item) => (
            <article key={item.title} className="border-l-2 border-accent pl-4">
              <h3 className="font-semibold">{item.title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-muted">{item.description}</p>
            </article>
          ))}
        </div>
      </div>
    </section>
  );
}