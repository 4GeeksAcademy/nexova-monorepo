import type { Metadata } from "next";
import Link from "next/link";
import { ApplicationForm } from "../components/application/ApplicationForm";
import { BackgroundDecor } from "../components/landing/BackgroundDecor";
import { Footer } from "../components/landing/Footer";

export const metadata: Metadata = {
  title: "Solicitud de Servicios",
  description:
    "Completa tu solicitud en Nexova Solutions para recibir una propuesta de consultoria en seleccion, soporte y formacion corporativa.",
};

const contactSchema = {
  "@context": "https://schema.org",
  "@type": "ContactPage",
  name: "Solicitud de Servicios - Nexova Solutions",
  url: "https://nexova.example.com/application",
  about: {
    "@type": "ProfessionalService",
    name: "Nexova Solutions",
    address: {
      "@type": "PostalAddress",
      addressLocality: "Valencia",
      addressCountry: "ES",
    },
    contactPoint: {
      "@type": "ContactPoint",
      contactType: "customer support",
      email: "hola@nexovasolutions.com",
      telephone: "+34 960 000 000",
    },
  },
};

export default function ApplicationPage() {
  return (
    <div className="relative isolate min-h-screen">
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(contactSchema) }}
      />
      <BackgroundDecor variant="application" />

      <header className="border-b border-line bg-background/90">
        <div className="mx-auto flex w-full max-w-3xl items-center justify-between gap-4 px-4 py-4 sm:px-6">
          <Link
            href="/"
            className="link py-1 text-sm"
            aria-label="Volver a la pagina principal"
          >
            ← Volver al inicio
          </Link>
          <p className="title text-sm">Nexova Solutions</p>
        </div>
      </header>

      <main className="mx-auto w-full max-w-3xl px-4 py-12 sm:px-6 sm:py-16">
        <section className="mb-10">
          <h1 className="title text-3xl sm:text-4xl">
            Solicitud de servicios
          </h1>
          <p className="mt-4 max-w-2xl text-sm leading-relaxed text-muted">
            Comparte los detalles de tu empresa y objetivos. Validaremos tu
            informacion y un consultor te contactara con una propuesta personalizada.
          </p>
        </section>

        <section className="card sm:p-8">
          <ApplicationForm />
        </section>
      </main>

      <Footer compact />
    </div>
  );
}