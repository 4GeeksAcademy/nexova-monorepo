/**
 * Pantalla de consentimiento del LinkedIn simulado (solo desarrollo, `LINKEDIN_MOCK=true`).
 * La API solo acepta estos códigos si también tiene el simulador activo.
 */
import { notFound } from "next/navigation";
import { connection } from "next/server";
import { CandidateShell, Field, Notice, PRIMARY_BUTTON, TEXT_LINK } from "@/app/components/candidate/ui";

export default async function LinkedInMockPage({
  searchParams,
}: {
  searchParams: Promise<{ state?: string | string[] }>;
}) {
  await connection(); // la variable se lee en cada petición, no en `next build`
  if (process.env.LINKEDIN_MOCK !== "true") notFound();
  const { state } = await searchParams;
  const flowState = typeof state === "string" ? state : "";

  return (
    <CandidateShell title="LinkedIn simulado">
      <Notice tone="warning">Entorno de desarrollo: esto no es LinkedIn.</Notice>
      <form action="/auth/callback/linkedin" method="get" className="space-y-4">
        <input type="hidden" name="state" value={flowState} />
        <Field label="Identidad (mock:<sub>)" name="code" required defaultValue="mock:li-sub-alex-001" />
        <p className="text-xs text-muted">
          Vinculada en el seed: <code>mock:li-sub-alex-001</code>. Sin vincular: <code>mock:li-sub-unknown-999</code>.
        </p>
        <button type="submit" className={PRIMARY_BUTTON}>
          Autorizar
        </button>
      </form>
      <a href="/auth/callback/linkedin?error=user_cancelled_login" className={`block text-sm ${TEXT_LINK}`}>
        Cancelar
      </a>
    </CandidateShell>
  );
}
