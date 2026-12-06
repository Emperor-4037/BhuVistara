"use client";

import { useId, useState } from "react";
import type { Meta } from "@/lib/types";

export function SourceFooter({ meta, extra }: { meta?: Meta; extra?: string }) {
  if (!meta) return null;
  const sources = meta.sources.map((s) => `${s.source_id} (licence: ${s.licence ?? "to-verify"})`).join("; ");
  return (
    <footer className="mt-3 rounded border border-slate-300 bg-white p-3 text-sm text-slate-800" aria-label="Data source">
      <p>
        <strong>As of:</strong> {meta.as_of}
      </p>
      <p>
        <strong>Sources:</strong> {sources || "none listed"}
      </p>
      {extra ? <p>{extra}</p> : null}
    </footer>
  );
}

export function GuardrailBanner({ banner, label = "Notice" }: { banner: string | null | undefined; label?: string }) {
  if (!banner) return null;
  return (
    <section
      role="region"
      aria-label={label}
      className="mb-4 rounded border-2 border-orange-800 bg-orange-100 p-3 text-base font-semibold text-orange-950"
      data-testid="guardrail-banner"
    >
      {banner}
    </section>
  );
}

export function Warnings({ warnings }: { warnings: string[] | undefined }) {
  if (!warnings || warnings.length === 0) return null;
  return (
    <ul className="my-3 list-disc rounded border border-amber-700 bg-amber-50 p-3 pl-8 text-sm text-amber-950" aria-label="Warnings">
      {warnings.map((w) => (
        <li key={w}>{w}</li>
      ))}
    </ul>
  );
}

export function DefinitionTooltip({ term, definition }: { term: string; definition: string }) {
  const [open, setOpen] = useState(false);
  const id = useId();
  return (
    <span className="relative inline-block">
      <button
        type="button"
        aria-describedby={open ? id : undefined}
        aria-expanded={open}
        onClick={() => setOpen((v) => !v)}
        onBlur={() => setOpen(false)}
        onKeyDown={(e) => {
          if (e.key === "Escape") setOpen(false);
        }}
        className="rounded border border-slate-600 px-1 text-sm font-medium text-slate-900"
      >
        {term} <span aria-hidden="true">(i)</span>
        <span className="sr-only">definition</span>
      </button>
      {open ? (
        <span
          id={id}
          role="tooltip"
          className="absolute left-0 top-full z-10 mt-1 w-72 max-w-[80vw] rounded border border-slate-500 bg-white p-2 text-sm text-slate-900 shadow"
        >
          {definition}
        </span>
      ) : null}
    </span>
  );
}

export function Loading({ label = "Loading" }: { label?: string }) {
  return (
    <p role="status" className="py-4 text-slate-800">
      {label}…
    </p>
  );
}

export function ErrorNote({ message }: { message: string }) {
  return (
    <p role="alert" className="rounded border border-red-800 bg-red-50 p-3 text-red-950">
      {message}
    </p>
  );
}
