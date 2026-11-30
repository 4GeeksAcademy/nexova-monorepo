"use client";

import Link from "next/link";
import { type FormEvent, useState } from "react";
import { CandidateShell, Field, Notice, PRIMARY_BUTTON, TEXT_LINK } from "@/app/components/candidate/ui";
import { clearToken, errorMessage, resetPassword } from "@/lib/candidate-api";

export default function CandidateResetPasswordPage() {
  const [password, setPassword] = useState("");
  const [success, setSuccess] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setBusy(true);
    try {
      const token = new URLSearchParams(window.location.search).get("token") ?? "";
      setSuccess(await resetPassword(token, password));
      clearToken(); // el cambio de contraseña revoca las sesiones anteriores
    } catch (failure) {
      setError(errorMessage(failure));
    }
    setBusy(false);
  }

  return (
    <CandidateShell title="Nueva contraseña">
      {success && <Notice tone="success">{success}</Notice>}
      {error && <Notice tone="error">{error}</Notice>}
      {!success && (
        <form onSubmit={handleSubmit} className="space-y-4">
          <Field label="Contraseña (mínimo 8 caracteres)" type="password" required minLength={8} autoComplete="new-password" value={password} onChange={(e) => setPassword(e.target.value)} />
          <button type="submit" disabled={busy} className={PRIMARY_BUTTON}>
            Guardar contraseña
          </button>
        </form>
      )}
      <Link href="/candidate/login" className={`block text-sm ${TEXT_LINK}`}>
        Ir a iniciar sesión
      </Link>
    </CandidateShell>
  );
}
