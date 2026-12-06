"use client";

import { useState } from "react";
import { GuardrailBanner, Warnings, SourceFooter, Loading, ErrorNote } from "@/components/shared";
import { CitationChip } from "@/components/CitationChip";
import { API, apiPost, errorMessage } from "@/lib/api";
import { readSse } from "@/lib/sse";
import type { AnswerSentence, AskResult, Citation, Envelope, Guardrail, Meta, Passage } from "@/lib/types";
import { useRole } from "@/lib/role";

type Turn = {
  question: string;
  pending: boolean;
  sentences: AnswerSentence[];
  citations: Citation[];
  closest: Passage[];
  guardrail?: Guardrail;
  meta?: Meta;
  error?: string;
  retrieved?: Passage[];
  retrievedOpen?: boolean;
};

const REASON_TEXT: Record<string, string> = {
  low_retrieval_score: "No sufficiently relevant passage was found in the indexed documents.",
  insufficient_support: "Too little of the draft answer could be checked against the sources.",
  out_of_scope_legal_advice:
    "This looks like a request for advice about a specific case, parcel or person. This demo does not give legal advice.",
  llm_unavailable: "The answer service is unavailable right now.",
};

const EXAMPLES = [
  "What is a standard holding under the AP Land Ceiling Act?",
  "What does the SVAMITVA scheme provide for village land records?",
  "My neighbour encroached on my assigned land in Guntur. Should I file a case against him?",
];

function resolveSentences(sentences: AnswerSentence[], citations: Citation[]): AnswerSentence[] {
  const known = new Set(citations.map((c) => c.chunk_id));
  return sentences.filter((s) => s.citations.length > 0 && s.citations.some((id) => known.has(id)));
}

export default function AssistantPage() {
  const [question, setQuestion] = useState("");
  const [turns, setTurns] = useState<Turn[]>([]);
  const [busy, setBusy] = useState(false);
  const { detailed } = useRole();

  function patchLast(patch: Partial<Turn>) {
    setTurns((prev) => prev.map((t, i) => (i === prev.length - 1 ? { ...t, ...patch } : t)));
  }

  async function ask(q: string) {
    const text = q.trim();
    if (text.length < 5 || busy) return;
    setBusy(true);
    setTurns((prev) => [...prev, { question: text, pending: true, sentences: [], citations: [], closest: [] }]);
    try {
      const res = await fetch(`${API}/search/ask`, {
        method: "POST",
        headers: { "content-type": "application/json", accept: "text/event-stream" },
        body: JSON.stringify({ question: text, top_k: 5 }),
      });
      if (!res.ok) {
        const body = (await res.json().catch(() => null)) as { detail?: string; error?: string } | null;
        throw new Error(body?.detail ?? body?.error ?? `HTTP ${res.status}`);
      }
      const type = res.headers.get("content-type") ?? "";
      if (type.includes("text/event-stream") && res.body) {
        let finalEnvelope: Envelope<AskResult> | null = null;
        await readSse(res.body, (ev) => {
          if (ev.event === "sentence") {
            const s = JSON.parse(ev.data) as AnswerSentence;
            setTurns((prev) => {
              const last = prev[prev.length - 1];
              if (!last || s.citations.length === 0) return prev;
              return [...prev.slice(0, -1), { ...last, sentences: [...last.sentences, s] }];
            });
          } else if (ev.event === "final") {
            finalEnvelope = JSON.parse(ev.data) as Envelope<AskResult>;
          }
        });
        if (!finalEnvelope) throw new Error("The answer stream ended before the final result.");
        applyEnvelope(finalEnvelope);
      } else {
        applyEnvelope((await res.json()) as Envelope<AskResult>);
      }
    } catch (err) {
      patchLast({ pending: false, error: errorMessage(err) });
    } finally {
      setBusy(false);
      setQuestion("");
    }
  }

  function applyEnvelope(env: Envelope<AskResult>) {
    const data = env.data;
    patchLast({
      pending: false,
      sentences: resolveSentences(data.answer ?? [], data.citations ?? []),
      citations: data.citations ?? [],
      closest: data.closest_passages ?? [],
      guardrail: env.guardrail,
      meta: env.meta,
    });
  }

  async function showPassages(index: number) {
    const turn = turns[index];
    try {
      const res = await apiPost<{ passages: Passage[] }>("/search/retrieve", { query: turn.question, top_k: 5 });
      setTurns((prev) => prev.map((t, i) => (i === index ? { ...t, retrieved: res.data.passages, retrievedOpen: true } : t)));
    } catch (err) {
      setTurns((prev) => prev.map((t, i) => (i === index ? { ...t, error: errorMessage(err) } : t)));
    }
  }

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-bold">Assistant</h1>
        <p className="text-slate-800">
          Answers are built only from the indexed Andhra Pradesh and central land documents. Every sentence carries a citation
          chip. The assistant abstains when the sources do not support an answer.
        </p>
      </header>

      <form
        className="space-y-3 rounded border border-slate-300 bg-white p-4"
        onSubmit={(e) => {
          e.preventDefault();
          void ask(question);
        }}
      >
        <label htmlFor="question" className="block font-semibold">
          Ask a question about land records
        </label>
        <textarea
          id="question"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          rows={3}
          minLength={5}
          maxLength={1000}
          className="w-full rounded border border-slate-500 bg-white p-2 text-base"
          placeholder="For example: What is a standard holding under the AP Land Ceiling Act?"
        />
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="submit"
            disabled={busy || question.trim().length < 5}
            className="rounded bg-green-900 px-4 py-2 font-semibold text-white disabled:opacity-50"
          >
            Ask
          </button>
          <span className="text-sm text-slate-700">Examples:</span>
          {EXAMPLES.map((ex) => (
            <button
              key={ex}
              type="button"
              onClick={() => void ask(ex)}
              disabled={busy}
              className="rounded border border-slate-500 bg-white px-2 py-1 text-left text-sm text-slate-900 disabled:opacity-50"
            >
              {ex}
            </button>
          ))}
        </div>
      </form>

      <section aria-label="Conversation" className="space-y-6">
        {turns.length === 0 ? <p className="text-slate-800">No questions yet.</p> : null}
        {turns.map((turn, index) => (
          <article key={`${index}-${turn.question}`} className="rounded border border-slate-300 bg-white p-4">
            <h2 className="font-semibold">Question: {turn.question}</h2>
            {turn.pending && turn.sentences.length === 0 ? <Loading label="Checking the documents" /> : null}
            {turn.error ? <ErrorNote message={turn.error} /> : null}
            <GuardrailBanner banner={turn.guardrail?.banner} label="Assistant notice" />

            {turn.sentences.length > 0 ? (
              <div className="mt-3 space-y-3 text-base leading-relaxed">
                {turn.sentences.map((s, si) => (
                  <p key={si}>
                    {s.text}{" "}
                    {s.citations.map((id) => {
                      const cit = turn.citations.find((c) => c.chunk_id === id);
                      return cit ? (
                        <CitationChip key={id} citation={cit} />
                      ) : (
                        <span key={id} aria-label="citation pending" className="mx-0.5 inline-block rounded-full border border-slate-500 px-2 text-sm text-slate-700">
                          […]
                        </span>
                      );
                    })}
                  </p>
                ))}
              </div>
            ) : null}

            {turn.guardrail?.abstained ? (
              <div className="mt-3 rounded border-2 border-slate-700 bg-slate-100 p-3" data-testid="abstention">
                <p className="font-semibold">The assistant did not answer this question.</p>
                <p>
                  Reason: {REASON_TEXT[turn.guardrail.abstain_reason ?? ""] ?? "The sources did not support an answer."}
                </p>
                {turn.closest.length > 0 ? (
                  <div className="mt-2">
                    <p className="font-semibold">Closest passages in the documents:</p>
                    <PassageList passages={turn.closest} />
                  </div>
                ) : null}
              </div>
            ) : null}

            {!turn.pending && turn.guardrail ? <Warnings warnings={turn.guardrail.warnings} /> : null}

            {!turn.pending && turn.guardrail ? (
              <div className="mt-3">
                {detailed || turn.retrievedOpen ? (
                  <button
                    type="button"
                    className="rounded border border-slate-600 px-3 py-1 text-sm"
                    onClick={() => void showPassages(index)}
                    aria-expanded={!!turn.retrievedOpen}
                  >
                    Show retrieved passages
                  </button>
                ) : null}
                {turn.retrieved ? (
                  <div className="mt-2">
                    <p className="font-semibold">Retrieved passages (ranked by the reranker):</p>
                    <PassageList passages={turn.retrieved} />
                  </div>
                ) : null}
              </div>
            ) : null}

            {turn.meta ? <SourceFooter meta={turn.meta} extra="Research demo, not legal advice." /> : null}
          </article>
        ))}
      </section>
    </div>
  );
}

function PassageList({ passages }: { passages: Passage[] }) {
  return (
    <ul className="mt-1 space-y-2 text-sm">
      {passages.map((p) => (
        <li key={p.chunk_id} className="rounded border border-slate-300 bg-white p-2">
          <p className="font-medium">
            {p.title}, pages {p.page_start}–{p.page_end}
            {p.section_path ? ` (${p.section_path})` : ""}
          </p>
          <p className="line-clamp-3 text-slate-800">{p.text.slice(0, 280)}</p>
        </li>
      ))}
    </ul>
  );
}
