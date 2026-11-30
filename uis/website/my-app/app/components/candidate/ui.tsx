import Link from "next/link";
import type { InputHTMLAttributes, ReactNode } from "react";

export const PRIMARY_BUTTON = "btn btn-primary w-full";
export const SECONDARY_BUTTON = "btn btn-secondary w-full";
export const LINKEDIN_BUTTON = "btn w-full bg-[#0a66c2] text-white enabled:hover:bg-[#004182]";
export const TEXT_LINK = "link";

export function CandidateShell({ title, children }: { title: string; children: ReactNode }) {
  return (
    <main className="relative isolate flex min-h-screen items-center justify-center px-4 py-12">
      <div className="card w-full max-w-md sm:p-8">
        <Link href="/" className={`text-sm ${TEXT_LINK}`}>
          ← Nexova Solutions
        </Link>
        <p className="eyebrow mt-8">Portal de candidatos</p>
        <h1 className="title mt-2 text-3xl">{title}</h1>
        <div className="mt-6 space-y-4">{children}</div>
      </div>
    </main>
  );
}

export function Field({ label, ...input }: { label: string } & InputHTMLAttributes<HTMLInputElement>) {
  return (
    <label className="block space-y-1">
      <span className="text-sm font-medium">{label}</span>
      <input
        {...input}
        className="input"
      />
    </label>
  );
}

const TONES = {
  error: "border-danger/30 bg-danger-soft text-danger",
  success: "border-accent/40 bg-accent-soft text-accent",
  warning: "border-warning/40 bg-warning-soft text-warning",
};

export function Notice({ tone, children }: { tone: keyof typeof TONES; children: ReactNode }) {
  return (
    <div role={tone === "error" ? "alert" : "status"} className={`rounded-lg border px-3 py-2 text-sm leading-relaxed ${TONES[tone]}`}>
      {children}
    </div>
  );
}
