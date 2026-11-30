"use client";

import Link from "next/link";
import { type FormEvent, useState } from "react";
import { CandidateShell, Field, Notice, PRIMARY_BUTTON, TEXT_LINK } from "@/app/components/candidate/ui";
import { errorMessage, forgotPassword } from "@/lib/candidate-api";

export default function CandidateForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [success, setSuccess] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setSuccess("");
    setBusy(true);
    try {
      setSuccess(await forgotPassword(email));
    } catch (failure) {
      setError(errorMessage(failure));
    }
    setBusy(false);
  }

  return (
    <CandidateShell title="Crear o recuperar contraseña">
      {success && <Notice tone="success">{success}</Notice>}
      {error && <Notice tone="error">{error}</Notice>}
      <form onSubmit={handleSubmit} className="space-y-4">
        <Field label="Email" type="email" required autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} />
        <button type="submit" disabled={busy} className={PRIMARY_BUTTON}>
          Enviar enlace
        </button>
      </form>
      <Link href="/candidate/login" className={`block text-sm ${TEXT_LINK}`}>
        Volver a iniciar sesión
      </Link>
    </CandidateShell>
  );
}
