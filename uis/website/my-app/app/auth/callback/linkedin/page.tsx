"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { CandidateShell, Notice, TEXT_LINK } from "@/app/components/candidate/ui";
import { completeLinkedIn, errorMessage, type Intent, setFlash, takeIntent } from "@/lib/candidate-api";

interface Failure {
  message: string;
  intent: Intent | null;
}

const EXPIRED = "La solicitud de LinkedIn no es válida o ha caducado. Vuelve a intentarlo.";
const CANCELLED = "No se completó la conexión con LinkedIn.";

export default function LinkedInCallbackPage() {
  const router = useRouter();
  const [failure, setFailure] = useState<Failure | null>(null);
  const started = useRef(false);

  useEffect(() => {
    // El `state` es de un solo uso: el callback se procesa una única vez.
    if (started.current) return;
    started.current = true;

    const params = new URLSearchParams(window.location.search);
    const code = params.get("code");
    const state = params.get("state");
    const providerError = params.get("error");
    const intent = takeIntent();
    // El código no se queda en la barra de direcciones ni en el historial.
    window.history.replaceState(null, "", window.location.pathname);

    async function complete() {
      if (providerError) return setFailure({ message: CANCELLED, intent });
      if (!intent || !code || !state) return setFailure({ message: EXPIRED, intent });
      try {
        await completeLinkedIn(intent, code, state);
      } catch (error) {
        return setFailure({ message: errorMessage(error), intent });
      }
      if (intent === "link") setFlash("LinkedIn se ha vinculado correctamente a tu cuenta.");
      router.replace("/candidate/profile");
    }

    void complete();
  }, [router]);

  return (
    <CandidateShell title="LinkedIn">
      {!failure && <p className="text-sm text-muted">Verificando con LinkedIn…</p>}
      {failure && (
        <>
          <Notice tone="error">{failure.message}</Notice>
          {failure.intent === "link" ? (
            <Link href="/candidate/profile" className={`block text-sm ${TEXT_LINK}`}>
              Volver a mi perfil
            </Link>
          ) : (
            <>
              <Link href="/candidate/register" className={`block text-sm ${TEXT_LINK}`}>
                Registrarme
              </Link>
              <Link href="/candidate/login" className={`block text-sm ${TEXT_LINK}`}>
                Volver a iniciar sesión
              </Link>
            </>
          )}
        </>
      )}
    </CandidateShell>
  );
}
