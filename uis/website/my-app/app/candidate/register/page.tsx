"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { type FormEvent, useState } from "react";
import { CandidateShell, Field, Notice, PRIMARY_BUTTON, TEXT_LINK } from "@/app/components/candidate/ui";
import { errorMessage, register } from "@/lib/candidate-api";

export default function CandidateRegisterPage() {
  const router = useRouter();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setBusy(true);
    try {
      await register(name.trim(), email, password);
      router.push("/candidate/profile");
    } catch (failure) {
      setError(errorMessage(failure));
      setBusy(false);
    }
  }

  return (
    <CandidateShell title="Crear cuenta">
      {error && <Notice tone="error">{error}</Notice>}
      <form onSubmit={handleSubmit} className="space-y-4">
        <Field label="Nombre" autoComplete="name" value={name} onChange={(e) => setName(e.target.value)} />
        <Field label="Email" type="email" required autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} />
        <Field label="Contraseña (mínimo 8 caracteres)" type="password" required minLength={8} autoComplete="new-password" value={password} onChange={(e) => setPassword(e.target.value)} />
        <button type="submit" disabled={busy} className={PRIMARY_BUTTON}>
          Registrarme
        </button>
      </form>
      <p className="text-center text-sm text-muted">
        ¿Ya tienes cuenta?{" "}
        <Link href="/candidate/login" className={TEXT_LINK}>
          Inicia sesión
        </Link>
      </p>
    </CandidateShell>
  );
}
