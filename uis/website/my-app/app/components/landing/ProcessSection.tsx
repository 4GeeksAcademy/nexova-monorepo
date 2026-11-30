const processSteps = [
  {
    step: "Paso 1",
    title: "Diagnostico",
    description:
      "Alineamos objetivos, perfiles y capacidades con tus necesidades de negocio.",
  },
  {
    step: "Paso 2",
    title: "Ejecucion",
    description:
      "Activamos procesos de seleccion, soporte o formacion con seguimiento continuo.",
  },
  {
    step: "Paso 3",
    title: "Optimizacion",
    description:
      "Medimos resultados, ajustamos estrategia y mejoramos rendimiento de forma iterativa.",
  },
];

export function ProcessSection() {
  return (
    <section id="proceso" className="border-t border-line py-16 sm:py-20">
      <div className="mx-auto w-full max-w-5xl px-4 sm:px-6">
        <h2 className="title text-2xl sm:text-3xl">
          Como trabajamos contigo
        </h2>
        <ol className="mt-10 grid gap-4 md:grid-cols-3">
          {processSteps.map((item) => (
            <li key={item.step} className="card">
              <p className="eyebrow">
                {item.step}
              </p>
              <h3 className="mt-3 text-base font-semibold">{item.title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-muted">{item.description}</p>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}