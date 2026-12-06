"use client";

import { useId, useState } from "react";
import type { Citation } from "@/lib/types";
import { checkedLabel, legalStatusLabel } from "@/lib/format";

export function CitationChip({ citation }: { citation: Citation }) {
  const [open, setOpen] = useState(false);
  const id = useId();
  const pdfLink = `/api/v1/repository/documents/${encodeURIComponent(citation.doc_id)}/file#page=${citation.page_start}`;
  return (
    <span className="relative inline-block align-baseline">
      <button
        type="button"
        aria-expanded={open}
        aria-controls={id}
        aria-label={`Citation ${citation.ref}: ${citation.title}`}
        onClick={() => setOpen((v) => !v)}
        onKeyDown={(e) => {
          if (e.key === "Escape") setOpen(false);
        }}
        className="mx-0.5 inline-flex min-h-6 min-w-6 items-center justify-center rounded-full border border-green-900 bg-green-100 px-2 text-sm font-bold text-green-950"
      >
        [{citation.ref}]
      </button>
      {open ? (
        <span
          id={id}
          role="dialog"
          aria-label={`Citation ${citation.ref} details`}
          className="absolute left-0 top-full z-20 mt-1 block w-80 max-w-[85vw] rounded border border-slate-600 bg-white p-3 text-left text-sm font-normal text-slate-900 shadow-lg"
        >
          <span className="block font-semibold">{citation.title}</span>
          {citation.section_path ? <span className="block">Section: {citation.section_path}</span> : null}
          <span className="block">
            Pages {citation.page_start}
            {citation.page_end && citation.page_end !== citation.page_start ? `–${citation.page_end}` : ""}
            {citation.is_ocr ? " (text recognised by OCR)" : ""}
          </span>
          <span className="block">Legal status: {legalStatusLabel(citation.legal_status)}</span>
          <span className="block">Status checked on: {checkedLabel(citation.status_checked_on)}</span>
          <q className="mt-2 block text-slate-800">{citation.quote.slice(0, 400)}</q>
          <a className="mt-2 inline-block font-semibold text-blue-900 underline" href={pdfLink} target="_blank" rel="noreferrer">
            Open at page {citation.page_start}
          </a>
          <button type="button" className="mt-2 block text-sm underline" onClick={() => setOpen(false)}>
            Close
          </button>
        </span>
      ) : null}
    </span>
  );
}
