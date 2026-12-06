"use client";

import { useQuery } from "@tanstack/react-query";
import { useMemo, useState, type FormEvent } from "react";
import { apiGet, errorMessage } from "@/lib/api";
import type { Dataset, Document, UploadResult, Envelope } from "@/lib/types";
import { checkedLabel, legalStatusLabel } from "@/lib/format";
import { ErrorNote, Loading, SourceFooter, Warnings } from "@/components/shared";
import { useRole } from "@/lib/role";

type Selection = { kind: "dataset"; id: string } | { kind: "document"; id: string } | null;

export default function RepositoryPage() {
  const [component, setComponent] = useState("");
  const [docType, setDocType] = useState("");
  const [jurisdiction, setJurisdiction] = useState("");
  const [q, setQ] = useState("");
  const [selection, setSelection] = useState<Selection>(null);
  const { detailed } = useRole();

  const datasets = useQuery({
    queryKey: ["datasets", component, q],
    queryFn: () => apiGet<{ total: number; items: Dataset[] }>(`/repository/datasets?limit=200${component ? `&component=${component}` : ""}${q ? `&q=${encodeURIComponent(q)}` : ""}`),
  });
  const documents = useQuery({
    queryKey: ["documents", docType, jurisdiction, q],
    queryFn: () => {
      const params = new URLSearchParams({ limit: "200" });
      if (docType) params.set("doc_type", docType);
      if (jurisdiction) params.set("jurisdiction", jurisdiction);
      if (q) params.set("q", q);
      return apiGet<{ total: number; items: Document[] }>(`/repository/documents?${params.toString()}`);
    },
  });

  const componentOptions = useMemo(() => {
    const set = new Set<string>();
    for (const d of datasets.data?.data.items ?? []) for (const t of d.component_tags ?? []) set.add(t);
    return Array.from(set).sort();
  }, [datasets.data]);

  return (
    <div className="space-y-8">
      <header>
        <h1 className="text-2xl font-bold">Repository</h1>
        <p className="text-slate-800">
          Datasets and legal or programme documents used by the demo, with provenance and licence. Document legal status is shown
          as recorded; a null check date means the status has not yet been checked.
        </p>
      </header>

      <section aria-label="Filters" className="grid gap-3 rounded border border-slate-300 bg-white p-4 sm:grid-cols-2 lg:grid-cols-4">
        <div>
          <label htmlFor="f-q" className="block text-sm font-semibold">
            Search title or ID
          </label>
          <input id="f-q" value={q} onChange={(e) => setQ(e.target.value)} className="mt-1 w-full rounded border border-slate-500 p-2" />
        </div>
        <div>
          <label htmlFor="f-comp" className="block text-sm font-semibold">
            Component (datasets)
          </label>
          <select id="f-comp" value={component} onChange={(e) => setComponent(e.target.value)} className="mt-1 w-full rounded border border-slate-500 bg-white p-2">
            <option value="">All components</option>
            {componentOptions.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label htmlFor="f-type" className="block text-sm font-semibold">
            Document type
          </label>
          <select id="f-type" value={docType} onChange={(e) => setDocType(e.target.value)} className="mt-1 w-full rounded border border-slate-500 bg-white p-2">
            <option value="">All types</option>
            {["act", "rules", "amendment", "guideline", "sop", "manual", "metadata", "research", "review"].map((t) => (
              <option key={t} value={t}>
                {t}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label htmlFor="f-jur" className="block text-sm font-semibold">
            Jurisdiction
          </label>
          <select id="f-jur" value={jurisdiction} onChange={(e) => setJurisdiction(e.target.value)} className="mt-1 w-full rounded border border-slate-500 bg-white p-2">
            <option value="">All</option>
            <option value="AP">Andhra Pradesh</option>
            <option value="Central">Central</option>
            <option value="Other-State">Other state</option>
          </select>
        </div>
      </section>

      {selection ? <DetailPanel selection={selection} onClose={() => setSelection(null)} /> : null}

      <section aria-labelledby="ds-title" className="space-y-2">
        <h2 id="ds-title" className="text-xl font-semibold">
          Datasets {datasets.data ? `(${datasets.data.data.total})` : ""}
        </h2>
        {datasets.isPending ? <Loading label="Loading datasets" /> : null}
        {datasets.error ? <ErrorNote message={errorMessage(datasets.error)} /> : null}
        {datasets.data ? (
          <div className="relative overflow-x-auto rounded border border-slate-300 bg-white">
            <table aria-label="Datasets" className="w-full min-w-[30rem] text-sm">
              <thead className="bg-slate-100 text-left">
                <tr>
                  <th scope="col" className="p-2">Title</th>
                  {detailed ? <th scope="col" className="p-2">Dataset ID</th> : null}
                  <th scope="col" className="p-2">Licence</th>
                  <th scope="col" className="p-2">As of</th>
                  <th scope="col" className="p-2">PII</th>
                  <th scope="col" className="p-2"><span className="sr-only">Details</span></th>
                </tr>
              </thead>
              <tbody>
                {datasets.data.data.items.map((d) => (
                  <tr key={d.dataset_id} className="border-t border-slate-200">
                    <td className="p-2">{d.title}</td>
                    {detailed ? <td className="p-2 font-mono text-xs">{d.dataset_id}</td> : null}
                    <td className="p-2">{d.licence}</td>
                    <td className="p-2">{d.as_of_date}</td>
                    <td className="p-2">{d.pii_status}</td>
                    <td className="p-2">
                      <button type="button" className="underline" onClick={() => setSelection({ kind: "dataset", id: d.dataset_id })} aria-label={`Show details for ${d.title}`}>
                        Details
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : null}
        {datasets.data ? <SourceFooter meta={datasets.data.meta} /> : null}
      </section>

      <section aria-labelledby="doc-title" className="space-y-2">
        <h2 id="doc-title" className="text-xl font-semibold">
          Documents {documents.data ? `(${documents.data.data.total})` : ""}
        </h2>
        {documents.isPending ? <Loading label="Loading documents" /> : null}
        {documents.error ? <ErrorNote message={errorMessage(documents.error)} /> : null}
        {documents.data ? (
          <div className="relative overflow-x-auto rounded border border-slate-300 bg-white">
            <table aria-label="Documents" className="w-full min-w-[30rem] text-sm">
              <thead className="bg-slate-100 text-left">
                <tr>
                  <th scope="col" className="p-2">Title</th>
                  <th scope="col" className="p-2">Type</th>
                  <th scope="col" className="p-2">Jurisdiction</th>
                  <th scope="col" className="p-2">Legal status</th>
                  <th scope="col" className="p-2"><span className="sr-only">Details</span></th>
                </tr>
              </thead>
              <tbody>
                {documents.data.data.items.map((d) => (
                  <tr key={d.doc_id} className="border-t border-slate-200">
                    <td className="p-2">{d.title}</td>
                    <td className="p-2">{d.doc_type}</td>
                    <td className="p-2">{d.jurisdiction}</td>
                    <td className="p-2">{legalStatusLabel(d.legal_status)}</td>
                    <td className="p-2">
                      <button type="button" className="underline" onClick={() => setSelection({ kind: "document", id: d.doc_id })} aria-label={`Show details for ${d.title}`}>
                        Details
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : null}
        {documents.data ? <SourceFooter meta={documents.data.meta} /> : null}
      </section>

      <UploadForm />
    </div>
  );
}

function DetailPanel({ selection, onClose }: { selection: NonNullable<Selection>; onClose: () => void }) {
  const path = selection.kind === "dataset" ? `/repository/datasets/${selection.id}` : `/repository/documents/${selection.id}`;
  const q = useQuery({ queryKey: ["detail", path], queryFn: () => apiGet<Dataset | Document>(path) });
  return (
    <aside aria-labelledby="detail-title" className="space-y-3 rounded border-2 border-slate-600 bg-white p-4">
      <div className="flex items-start justify-between gap-3">
        <h2 id="detail-title" className="text-xl font-semibold">
          {selection.kind === "dataset" ? "Dataset details" : "Document details"}
        </h2>
        <button type="button" onClick={onClose} className="rounded border border-slate-600 px-3 py-1">
          Close details
        </button>
      </div>
      {q.isPending ? <Loading label="Loading details" /> : null}
      {q.error ? <ErrorNote message={errorMessage(q.error)} /> : null}
      {q.data ? (
        selection.kind === "document" ? (
          <DocumentDetail envelope={q.data as Envelope<Document>} />
        ) : (
          <DatasetDetail envelope={q.data as Envelope<Dataset & { cleaning_log?: string }>} />
        )
      ) : null}
    </aside>
  );
}

function DocumentDetail({ envelope }: { envelope: Envelope<Document> }) {
  const d = envelope.data;
  const pii = (d.quality_flags?.pii_review ?? null) as { type: string; count: number; pages?: number[] }[] | null;
  const ocr = d.ocr_pages ?? [];
  const pdf = `/api/v1/repository/documents/${encodeURIComponent(d.doc_id)}/file`;
  return (
    <div className="space-y-3 text-sm">
      <p className="text-base font-semibold">{d.title}</p>
      <dl className="grid gap-2 sm:grid-cols-2">
        <div><dt className="font-semibold">Legal status</dt><dd>{legalStatusLabel(d.legal_status)}</dd></div>
        <div><dt className="font-semibold">Status checked on</dt><dd>{checkedLabel(d.status_checked_on)}</dd></div>
        <div><dt className="font-semibold">Licence</dt><dd>{d.licence}</dd></div>
        <div><dt className="font-semibold">Jurisdiction and type</dt><dd>{d.jurisdiction}, {d.doc_type}</dd></div>
        <div><dt className="font-semibold">Pages</dt><dd>{d.pages ?? "not reported"}</dd></div>
        <div><dt className="font-semibold">OCR pages</dt><dd>{ocr.length ? ocr.join(", ") : "none (text layer only)"}</dd></div>
        <div><dt className="font-semibold">Retrieved</dt><dd>{d.retrieved_at ?? "not reported"}</dd></div>
        <div><dt className="font-semibold">SHA-256</dt><dd className="break-all font-mono text-xs">{d.sha256 ?? "not reported"}</dd></div>
      </dl>
      <div>
        <p className="font-semibold">Personal-data review</p>
        {pii && pii.length > 0 ? (
          <ul className="list-disc pl-5">
            {pii.map((p) => (
              <li key={p.type}>
                {p.type}: {p.count} hits{p.pages?.length ? ` (pages ${p.pages.slice(0, 12).join(", ")})` : ""}. Values are not shown.
              </li>
            ))}
          </ul>
        ) : (
          <p>No review flags recorded.</p>
        )}
      </div>
      <p>
        <a className="font-semibold text-blue-900 underline" href={`${pdf}#page=1`} target="_blank" rel="noreferrer">
          Open PDF
        </a>
        {ocr.length ? (
          <>
            {" "}
            <a className="text-blue-900 underline" href={`${pdf}#page=${ocr[0]}`} target="_blank" rel="noreferrer">
              Open first OCR page ({ocr[0]})
            </a>
          </>
        ) : null}
      </p>
      <Warnings warnings={envelope.guardrail.warnings} />
      <SourceFooter meta={envelope.meta} />
    </div>
  );
}

function DatasetDetail({ envelope }: { envelope: Envelope<Dataset & { cleaning_log?: string }> }) {
  const d = envelope.data;
  return (
    <div className="space-y-3 text-sm">
      <p className="text-base font-semibold">{d.title}</p>
      <dl className="grid gap-2 sm:grid-cols-2">
        <div><dt className="font-semibold">Source</dt><dd>{d.source_id}</dd></div>
        <div><dt className="font-semibold">Licence</dt><dd>{d.licence}</dd></div>
        <div><dt className="font-semibold">As of</dt><dd>{d.as_of_date} ({d.as_of_basis})</dd></div>
        <div><dt className="font-semibold">Retrieved</dt><dd>{d.retrieved_at}</dd></div>
        <div><dt className="font-semibold">Rows</dt><dd>{d.row_count ?? "not applicable"}</dd></div>
        <div><dt className="font-semibold">PII status</dt><dd>{d.pii_status}</dd></div>
        <div><dt className="font-semibold">SHA-256</dt><dd className="break-all font-mono text-xs">{d.sha256}</dd></div>
      </dl>
      {d.quality_flags ? (
        <div>
          <p className="font-semibold">Quality flags</p>
          <pre className="max-h-40 overflow-auto rounded bg-slate-100 p-2 text-xs">{JSON.stringify(d.quality_flags, null, 2)}</pre>
        </div>
      ) : null}
      {d.cleaning_log ? <p className="text-slate-800">{d.cleaning_log.slice(0, 400)}</p> : null}
      <Warnings warnings={envelope.guardrail.warnings} />
      <SourceFooter meta={envelope.meta} />
    </div>
  );
}

function UploadForm() {
  const [result, setResult] = useState<UploadResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    const fd = new FormData(form);
    setBusy(true);
    setError(null);
    setResult(null);
    try {
      const res = await fetch("/api/v1/repository/uploads", { method: "POST", body: fd, headers: { accept: "application/json" } });
      const body = (await res.json()) as Envelope<UploadResult> & { detail?: string; error?: string };
      if (!res.ok) throw new Error(body.detail ?? body.error ?? `HTTP ${res.status}`);
      setResult(body.data);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section aria-labelledby="upload-title" className="space-y-3 rounded border border-slate-300 bg-white p-4">
      <h2 id="upload-title" className="text-xl font-semibold">
        Upload a file
      </h2>
      <p className="text-sm text-slate-800">
        Files are scanned for personal identifiers before storage. Files with Aadhaar, PAN, phone, email or relation-name hits are
        rejected and not stored.
      </p>
      <form onSubmit={submit} className="grid gap-3 sm:grid-cols-2">
        <div className="sm:col-span-2">
          <label htmlFor="u-file" className="block font-semibold">
            File (PDF, CSV or text)
          </label>
          <input id="u-file" name="file" type="file" required accept=".pdf,.csv,.txt" className="mt-1" />
        </div>
        <div>
          <label htmlFor="u-title" className="block font-semibold">
            Title
          </label>
          <input id="u-title" name="title" required className="mt-1 w-full rounded border border-slate-500 p-2" />
        </div>
        <div>
          <label htmlFor="u-src" className="block font-semibold">
            Source URL
          </label>
          <input id="u-src" name="source_url" required className="mt-1 w-full rounded border border-slate-500 p-2" />
        </div>
        <div>
          <label htmlFor="u-lic" className="block font-semibold">
            Licence
          </label>
          <input id="u-lic" name="licence" required defaultValue="to-verify" className="mt-1 w-full rounded border border-slate-500 p-2" />
        </div>
        <div>
          <label htmlFor="u-asof" className="block font-semibold">
            As-of date (optional)
          </label>
          <input id="u-asof" name="as_of_date" type="date" className="mt-1 w-full rounded border border-slate-500 p-2" />
        </div>
        <div className="sm:col-span-2">
          <button type="submit" disabled={busy} className="rounded bg-green-900 px-4 py-2 font-semibold text-white disabled:opacity-50">
            {busy ? "Scanning…" : "Upload and scan"}
          </button>
        </div>
      </form>
      {error ? <ErrorNote message={error} /> : null}
      {result ? (
        <div role="status" className={`rounded border-2 p-3 ${result.decision === "accepted" ? "border-green-900 bg-green-50" : "border-red-800 bg-red-50"}`}>
          {result.decision === "accepted" ? (
            <p className="font-semibold">Accepted. Dataset ID: {result.dataset_id}</p>
          ) : (
            <p className="font-semibold">Rejected: personal identifiers were found, so the file was not stored.</p>
          )}
          {result.pii_hits.length > 0 ? (
            <ul className="mt-2 list-disc pl-5 text-sm">
              {result.pii_hits.map((h) => (
                <li key={h.type}>
                  {h.type}: {h.count} hit{h.count === 1 ? "" : "s"}
                </li>
              ))}
            </ul>
          ) : null}
        </div>
      ) : null}
    </section>
  );
}
