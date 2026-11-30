"use client";

import { useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import {
  CandidateShell,
  LINKEDIN_BUTTON,
  Notice,
  PRIMARY_BUTTON,
  SECONDARY_BUTTON,
} from "@/app/components/candidate/ui";
import {
  ApiError,
  type Candidate,
  clearToken,
  errorMessage,
  type FederatedStatus,
  forgotPassword,
  getFederatedStatus,
  getToken,
  me,
  startLinkedIn,
  takeFlash,
  unlinkLinkedIn,
} from "@/lib/candidate-api";

interface Account {
  candidate: Candidate;
  federated: FederatedStatus;
}

async function fetchAccount(): Promise<Account> {
  const [candidate, federated] = await Promise.all([me(), getFederatedStatus()]);
  return { candidate, federated };
}

export default function CandidateProfilePage() {
  const router = useRouter();
  const [account, setAccount] = useState<Account | null>(null);
  const [success, setSuccess] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const loaded = useRef(false);

  /** 401 → sesión caducada o revocada: se cierra y se vuelve al login. */
  const fail = useCallback(
    (failure: unknown) => {
      if (failure instanceof ApiError && failure.status === 401) {
        clearToken();
        router.replace("/candidate/login");
        return;
      }
      setError(errorMessage(failure));
    },
    [router],
  );

  const load = useCallback(
    () =>
      fetchAccount().then((loadedAccount) => {
        setAccount(loadedAccount);
        setSuccess(takeFlash() ?? "");
      }),
    [],
  );

  useEffect(() => {
    if (loaded.current) return;
    loaded.current = true;
    if (!getToken()) {
      router.replace("/candidate/login");
      return;
    }
    load().catch(fail);
  }, [load, fail, router]);

  async function run(action: () => Promise<void>) {
    setError("");
    setSuccess("");
    setBusy(true);
    try {
      await action();
    } catch (failure) {
      fail(failure);
    }
    setBusy(false);
  }

  const unlink = () =>
    run(async () => {
      const federated = await unlinkLinkedIn();
      setAccount((current) => current && { ...current, federated });
      setConfirming(false);
      setSuccess("LinkedIn desvinculado. Ya no podrás usarlo para iniciar sesión.");
    });

  const requestPassword = () =>
    run(async () => {
      if (account) setSuccess(await forgotPassword(account.candidate.email));
    });

  function logout() {
    clearToken();
    router.push("/candidate/login");
  }

  const linkedin = account?.federated.providers.find((p) => p.provider === "linkedin");
  const onlyAccess = Boolean(linkedin) && account?.federated.has_password === false;

  return (
    <CandidateShell title="Mi perfil">
      {success && <Notice tone="success">{success}</Notice>}
      {error && <Notice tone="error">{error}</Notice>}
      {!account && !error && <p className="text-sm text-muted">Cargando…</p>}
      {!account && error && (
        <button type="button" className={SECONDARY_BUTTON} onClick={() => run(load)}>
          Reintentar
        </button>
      )}

      {account && (
        <>
          <div className="text-sm text-muted">
            {account.candidate.profile.name && (
              <p className="text-base font-semibold">{account.candidate.profile.name}</p>
            )}
            <p>{account.candidate.email}</p>
          </div>

          <section className="space-y-3 rounded-lg border border-line p-4" aria-labelledby="linkedin-title">
            <h2 id="linkedin-title" className="font-semibold">
              Acceso con LinkedIn
            </h2>
            {!linkedin && (
              <>
                <p className="text-sm text-muted">
                  No tienes LinkedIn vinculado. Vincúlalo para iniciar sesión más rápido.
                </p>
                <button type="button" disabled={busy} className={LINKEDIN_BUTTON} onClick={() => run(() => startLinkedIn("link"))}>
                  Vincular LinkedIn
                </button>
              </>
            )}
            {linkedin && (
              <>
                <p className="text-sm text-muted">
                  Proveedor vinculado: <strong className="text-foreground">LinkedIn</strong>
                  {linkedin.email_at_link_time && ` (${linkedin.email_at_link_time})`}, desde el{" "}
                  {new Date(linkedin.linked_at).toLocaleDateString("es-ES")}.
                </p>
                {onlyAccess && (
                  <>
                    <Notice tone="warning">
                      LinkedIn es tu único método de acceso. Para desvincularlo, crea antes una contraseña.
                    </Notice>
                    <button type="button" disabled={busy} className={PRIMARY_BUTTON} onClick={requestPassword}>
                      Enviarme el enlace para crear contraseña
                    </button>
                  </>
                )}
                {!confirming && (
                  <button type="button" disabled={busy || onlyAccess} className={SECONDARY_BUTTON} onClick={() => setConfirming(true)}>
                    Desvincular LinkedIn
                  </button>
                )}
                {confirming && (
                  <>
                    <Notice tone="warning">
                      Dejarás de poder entrar con LinkedIn. Seguirás accediendo con tu email y contraseña.
                    </Notice>
                    <button type="button" disabled={busy} className={PRIMARY_BUTTON} onClick={unlink}>
                      Confirmar desvinculación
                    </button>
                    <button type="button" disabled={busy} className={SECONDARY_BUTTON} onClick={() => setConfirming(false)}>
                      Cancelar
                    </button>
                  </>
                )}
              </>
            )}
          </section>
        </>
      )}

      <button type="button" className={SECONDARY_BUTTON} onClick={logout}>
        Cerrar sesión
      </button>
    </CandidateShell>
  );
}
