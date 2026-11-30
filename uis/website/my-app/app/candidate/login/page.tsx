"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { type FormEvent, useState } from "react";
import {
  CandidateShell,
  Field,
  LINKEDIN_BUTTON,
  Notice,
  PRIMARY_BUTTON,
  TEXT_LINK,
} from "@/app/components/candidate/ui";
import { errorMessage, login, startLinkedIn } from "@/lib/candidate-api";

export default function CandidateLoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setBusy(true);
    try {
      await login(email, password);
      router.push("/candidate/profile");
    } catch (failure) {
      setError(errorMessage(failure));
      setBusy(false);
    }
  }

  async function handleLinkedIn() {
    setError("");
    setBusy(true);
    try {
      await startLinkedIn("login");
    } catch (failure) {
      setError(errorMessage(failure));
      setBusy(false);
    }
  }

  return (
    <CandidateShell title="Iniciar sesión">
      {error && <Notice tone="error">{error}</Notice>}
      <form onSubmit={handleSubmit} className="space-y-4">
        <Field label="Email" type="email" required autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} />
        <Field label="Contraseña" type="password" required autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} />
        <p className="text-right text-sm">
          <Link href="/candidate/forgot-password" className={TEXT_LINK}>
            ¿Olvidaste tu contraseña?
          </Link>
        </p>
        <button type="submit" disabled={busy} className={PRIMARY_BUTTON}>
          Entrar
        </button>
      </form>
      <button type="button" onClick={handleLinkedIn} disabled={busy} className={LINKEDIN_BUTTON}>
        Continuar con LinkedIn
      </button>
      <p className="text-xs text-muted">
        Solo funciona si ya vinculaste LinkedIn desde tu perfil. No crea cuentas nuevas.
      </p>
      <p className="text-center text-sm text-muted">
        ¿No tienes cuenta?{" "}
        <Link href="/candidate/register" className={TEXT_LINK}>
          Regístrate
        </Link>
      </p>
    </CandidateShell>
  );
}
