"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { useParams } from "next/navigation";
import { ArrowLeft, Printer } from "lucide-react";
import ChatMessageContent from "@/components/chat-message-content";
import { Button } from "@/components/ui/button";
import { endpoints } from "@/lib/api";
import { Protected } from "@/lib/auth";
import {
  buildChatExport,
  formatTimestamp,
  groupHeading,
  imageDataUrl,
  openerExportImages,
  RECONSTRUCTED_NOTE,
  referenceLocation,
  turnSourcesLine,
  type ChatExport,
  type ReferenceGroup
} from "@/lib/chat-export";

/** Print-friendly view of a conversation; the browser's "Save as PDF" produces the PDF export. */
export default function ChatExportPage() {
  const params = useParams<{ sessionId: string }>();
  const sessionId = Number(params.sessionId);
  const [data, setData] = useState<ChatExport | null>(null);
  const [error, setError] = useState("");
  const printed = useRef(false);

  useEffect(() => {
    Promise.all([endpoints.chats(), endpoints.messages(sessionId)])
      .then(([chats, messages]) => {
        const title = chats.data.find((session) => session.id === sessionId)?.title ?? "Conversation";
        setData(buildChatExport(title, messages.data, openerExportImages(sessionId)));
      })
      .catch(() => setError("Could not load this conversation."));
  }, [sessionId]);

  useEffect(() => {
    if (!data || printed.current) return;
    if (new URLSearchParams(window.location.search).get("autoprint") !== "1") return;
    printed.current = true;
    // Let KaTeX and fonts finish laying out before the print dialog snapshots the page.
    const timer = window.setTimeout(() => window.print(), 400);
    return () => window.clearTimeout(timer);
  }, [data]);

  useEffect(() => {
    if (data) document.title = data.title;
  }, [data]);

  return (
    <Protected>
      <div className="min-h-screen bg-background print:bg-white">
        <div className="sticky top-0 z-10 flex items-center justify-between gap-3 border-b bg-card px-5 py-3 print:hidden">
          <Button asChild variant="outline" className="h-9">
            <Link href={`/chat/${sessionId}`}><ArrowLeft className="h-4 w-4" />Back to chat</Link>
          </Button>
          <div className="flex items-center gap-3">
            <span className="hidden text-xs text-muted-foreground sm:inline">Choose “Save as PDF” as the printer destination.</span>
            <Button className="h-9" onClick={() => window.print()} disabled={!data}>
              <Printer className="h-4 w-4" />Print / Save as PDF
            </Button>
          </div>
        </div>

        <article className="mx-auto max-w-3xl px-6 py-8 text-foreground print:max-w-none print:px-0 print:py-0 print:text-black">
          {error && <p className="text-sm text-red-600">{error}</p>}
          {!data && !error && <p className="text-sm text-muted-foreground">Loading conversation...</p>}
          {data && (
            <>
              <header className="mb-6 border-b pb-4">
                <h1 className="text-2xl font-semibold">{data.title}</h1>
                <dl className="mt-3 grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-sm text-muted-foreground print:text-neutral-700">
                  <dt>Exported</dt><dd>{formatTimestamp(data.exportedAt)}</dd>
                  <dt>Questions</dt><dd>{data.turns.length}</dd>
                  <dt>Documents</dt><dd>{data.documents.length ? data.documents.join("; ") : "none"}</dd>
                </dl>
              </header>

              {data.turns.map((turn, index) => (
                <section key={index} className="mb-8">
                  <div className="mb-3 break-inside-avoid rounded-md border-l-4 border-primary bg-muted px-4 py-3 print:bg-neutral-100">
                    <div className="mb-1 text-xs font-semibold uppercase tracking-wide text-muted-foreground print:text-neutral-600">
                      Question {index + 1}{turn.questionAt ? ` · ${formatTimestamp(turn.questionAt)}` : ""}
                    </div>
                    <p className="whitespace-pre-wrap text-sm leading-6">{turn.question || "(question not recorded)"}</p>
                    {turn.images.length > 0 && (
                      <div className="mt-2 flex flex-wrap gap-2">
                        {turn.images.map((image, imageIndex) => (
                          <img
                            key={imageIndex}
                            src={imageDataUrl(image)}
                            alt={image.name}
                            className="max-h-64 max-w-full rounded border bg-white object-contain"
                          />
                        ))}
                      </div>
                    )}
                  </div>
                  {turn.answer.trim()
                    ? <ChatMessageContent content={turn.answer} />
                    : <p className="text-sm italic text-muted-foreground">No answer was recorded.</p>}
                  {turnSourcesLine(turn) && (
                    <p className="mt-3 text-xs text-muted-foreground print:text-neutral-600">{turnSourcesLine(turn)}</p>
                  )}
                </section>
              ))}

              <section className="border-t pt-4">
                <h2 className="mb-3 text-lg font-semibold">References</h2>
                {data.references.length === 0 && (
                  <p className="text-sm text-muted-foreground">No document sources were recorded for this conversation.</p>
                )}
                {data.citedGroups.length > 0 && (
                  <ReferenceSection title="Cited in the answers" groups={data.citedGroups} />
                )}
                {data.otherGroups.length > 0 && (
                  <ReferenceSection
                    title="Other retrieved context (not cited)"
                    note="These passages were supplied to the model but are not cited in any answer."
                    groups={data.otherGroups}
                  />
                )}
                {data.references.some((reference) => reference.reconstructed) && (
                  <p className="text-xs italic text-muted-foreground print:text-neutral-600">{RECONSTRUCTED_NOTE}</p>
                )}
              </section>
            </>
          )}
        </article>
      </div>
    </Protected>
  );
}

function ReferenceSection({ title, note, groups }: { title: string; note?: string; groups: ReferenceGroup[] }) {
  return (
    <div className="mb-6">
      <h3 className="mb-1 text-sm font-semibold uppercase tracking-wide text-muted-foreground print:text-neutral-600">{title}</h3>
      {note && <p className="mb-3 text-xs italic text-muted-foreground print:text-neutral-600">{note}</p>}
      {groups.map((group) => (
        <div key={group.documentTitle} className="mb-4">
          <div className="mb-2 text-sm font-semibold">{groupHeading(group)}</div>
          <ol className="space-y-3">
            {group.references.map((reference) => (
              <li key={reference.number} className="break-inside-avoid text-sm">
                <span className="font-semibold">[{reference.number}]</span>{" "}
                <span className="text-muted-foreground print:text-neutral-700">{referenceLocation(reference)}</span>
                {reference.excerpt && (
                  <blockquote className="mt-1 border-l-2 pl-3 text-xs leading-5 print:text-neutral-800">{reference.excerpt}</blockquote>
                )}
              </li>
            ))}
          </ol>
        </div>
      ))}
    </div>
  );
}
