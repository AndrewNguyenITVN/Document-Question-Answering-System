"use client";

import Link from "next/link";
import { ChangeEvent, ClipboardEvent, DragEvent, useEffect, useRef, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { AlertTriangle, Brain, FileDown, ImagePlus, Loader2, Pencil, Printer, Send, Trash2, X, Zap } from "lucide-react";
import { AppShell } from "@/components/app-shell";
import ChatMessageContent from "@/components/chat-message-content";
import FeedbackControls from "@/components/feedback-controls";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Textarea } from "@/components/ui/textarea";
import { endpoints } from "@/lib/api";
import { buildChatExport, chatExportToMarkdown, exportFileName } from "@/lib/chat-export";
import { Protected } from "@/lib/auth";
import { cn, formatDate } from "@/lib/utils";
import type { ChatImageAttachment, ChatMessage, ChatSession, ChatStreamEvent, Feedback } from "@/types/api";

type PendingImage = ChatImageAttachment & {
  id: string;
  previewUrl: string;
};

type DisplayMessage = ChatMessage & {
  attachments?: PendingImage[];
  // Client-side placeholder that has not been persisted, so it cannot receive feedback.
  local?: boolean;
};

export default function ChatSessionPage() {
  const params = useParams<{ sessionId: string }>();
  const router = useRouter();
  const sessionId = Number(params.sessionId);
  const [sessions, setSessions] = useState<ChatSession[]>([]);
  const [messages, setMessages] = useState<DisplayMessage[]>([]);
  const [question, setQuestion] = useState("");
  const [images, setImages] = useState<PendingImage[]>([]);
  const [dragging, setDragging] = useState(false);
  const [thinking, setThinking] = useState(false);
  const [busy, setBusy] = useState(false);
  const [streamingMessageId, setStreamingMessageId] = useState<number | null>(null);
  const [streamStatus, setStreamStatus] = useState("");
  const [messageWarnings, setMessageWarnings] = useState<Record<number, string>>({});
  const [feedbackByMessage, setFeedbackByMessage] = useState<Record<number, Feedback>>({});
  const [exporting, setExporting] = useState(false);
  const bottom = useRef<HTMLDivElement>(null);
  const fileInput = useRef<HTMLInputElement>(null);

  useEffect(() => {
    endpoints.chats().then((res) => setSessions(res.data));
    endpoints.messages(sessionId).then((res) => setMessages(res.data));
    endpoints.sessionFeedback(sessionId)
      .then((res) => setFeedbackByMessage(Object.fromEntries(res.data.map((item) => [item.messageId, item]))))
      .catch(() => undefined);
  }, [sessionId]);

  useEffect(() => {
    bottom.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, streamStatus]);

  const currentSession = sessions.find((session) => session.id === sessionId);

  async function renameChat(id: number, currentTitle: string) {
    const nextTitle = window.prompt("New chat name", currentTitle)?.trim();
    if (!nextTitle || nextTitle === currentTitle) return;
    const res = await endpoints.updateChat(id, nextTitle);
    setSessions((prev) => prev.map((session) => session.id === id ? res.data : session));
  }

  async function deleteChat(id: number) {
    if (!window.confirm("Delete this chat? This cannot be undone.")) return;
    await endpoints.deleteChat(id);
    setSessions((prev) => prev.filter((session) => session.id !== id));
    if (id === sessionId) router.push("/chat");
  }

  async function exportMarkdown() {
    setExporting(true);
    try {
      // Export what is persisted on the server, including source records, rather than transient UI state.
      const res = await endpoints.messages(sessionId);
      const title = currentSession?.title ?? "Conversation";
      const markdown = chatExportToMarkdown(buildChatExport(title, res.data));
      const url = URL.createObjectURL(new Blob([markdown], { type: "text/markdown;charset=utf-8" }));
      const link = document.createElement("a");
      link.href = url;
      link.download = exportFileName(title, "md");
      link.click();
      URL.revokeObjectURL(url);
    } catch {
      window.alert("Could not export this conversation. Please try again.");
    } finally {
      setExporting(false);
    }
  }

  function exportPdf() {
    window.open(`/chat/${sessionId}/export?autoprint=1`, "_blank", "noopener");
  }

  async function addImageFiles(files: Iterable<File>) {
    const imageFiles = Array.from(files).filter((file) => file.type.startsWith("image/"));
    if (!imageFiles.length) return;
    const next = await Promise.all(imageFiles.map(readImageFile));
    setImages((prev) => [...prev, ...next].slice(0, 6));
  }

  function removeImage(id: string) {
    setImages((prev) => prev.filter((image) => image.id !== id));
  }

  function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    if (event.target.files) void addImageFiles(event.target.files);
    event.target.value = "";
  }

  function handlePaste(event: ClipboardEvent<HTMLTextAreaElement>) {
    const files = Array.from(event.clipboardData.items)
      .filter((item) => item.kind === "file")
      .map((item) => item.getAsFile())
      .filter((file): file is File => Boolean(file));
    if (files.length) void addImageFiles(files);
  }

  function handleDrop(event: DragEvent<HTMLDivElement>) {
    event.preventDefault();
    setDragging(false);
    void addImageFiles(event.dataTransfer.files);
  }

  async function ask() {
    if ((!question.trim() && images.length === 0) || busy) return;
    const text = question.trim() || "Describe the attached image.";
    if (messages.length === 0 && currentSession?.autoTitlePending) {
      const autoTitle = titleFromQuestion(text);
      setSessions((prev) => prev.map((session) => (
        session.id === sessionId ? { ...session, title: autoTitle, updatedAt: new Date().toISOString() } : session
      )));
    }
    const outgoingImages = images;
    const userId = Date.now();
    const assistantId = userId + 1;
    setQuestion("");
    setImages([]);
    setBusy(true);
    setStreamingMessageId(assistantId);
    setStreamStatus("Question received");
    setMessages((prev) => [
      ...prev,
      { id: userId, role: "USER", content: text, createdAt: new Date().toISOString(), sources: [], attachments: outgoingImages, local: true },
      { id: assistantId, role: "ASSISTANT", content: "", createdAt: new Date().toISOString(), sources: [], local: true }
    ]);

    let receivedAnswer = false;
    try {
      const res = await endpoints.askStream(sessionId, text, thinking, outgoingImages.map(({ name, contentType, data }) => ({ name, contentType, data })));
      if (!res.ok || !res.body) throw new Error(`Stream failed: ${res.status}`);
      await readChatStream(res.body, (event) => {
        if (event.type === "status") {
          setStreamStatus(statusText(event.status, event.message));
        } else if (event.type === "token") {
          if (event.text) receivedAnswer = true;
          setStreamStatus("Generating answer");
          setMessages((prev) => prev.map((msg) => (
            msg.id === assistantId ? { ...msg, content: msg.content + event.text } : msg
          )));
        } else if (event.type === "warning") {
          setMessageWarnings((prev) => ({ ...prev, [assistantId]: event.message }));
        } else if (event.type === "sources") {
          setMessages((prev) => prev.map((msg) => (
            msg.id === assistantId ? { ...msg, sources: event.sources } : msg
          )));
        } else if (event.type === "message") {
          setMessageWarnings((prev) => {
            const warning = prev[assistantId];
            if (!warning || event.message.id === assistantId) return prev;
            const next = { ...prev };
            delete next[assistantId];
            next[event.message.id] = warning;
            return next;
          });
          setMessages((prev) => prev.map((msg) => (
            msg.id === assistantId ? event.message : msg
          )));
        } else if (event.type === "error") {
          throw new Error(event.error);
        }
      });
    } catch (error) {
      if (receivedAnswer) {
        const errorText = error instanceof Error ? error.message : "Stream interrupted.";
        setMessages((prev) => prev.map((msg) => (
          msg.id === assistantId ? { ...msg, content: `${msg.content}\n\n[Stream interrupted: ${errorText}]` } : msg
        )));
        return;
      }
      setMessages((prev) => [
        ...prev.filter((msg) => msg.id !== assistantId),
        {
          id: assistantId,
          role: "ASSISTANT",
          content: "Unable to connect to the AI service. Please check the backend and BEAI services, then try again.",
          createdAt: new Date().toISOString(),
          sources: [],
          local: true
        }
      ]);
    } finally {
      setBusy(false);
      setStreamingMessageId(null);
      setStreamStatus("");
      endpoints.chats().then((res) => setSessions(res.data)).catch(() => undefined);
    }
  }

  return (
    <Protected>
      <AppShell>
        <div className="grid h-[calc(100vh-105px)] gap-5 lg:grid-cols-[280px_1fr]">
          <Card className="hidden overflow-hidden lg:block">
            <CardContent className="h-full space-y-2 overflow-auto p-3">
              {sessions.map((session) => (
                <div key={session.id} className={cn("flex items-center gap-2 rounded-md p-2 text-sm hover:bg-muted", session.id === sessionId && "bg-muted")}>
                  <Link href={`/chat/${session.id}`} className="min-w-0 flex-1">
                    <div className="truncate font-medium">{session.title}</div>
                    <div className="text-xs text-muted-foreground">{formatDate(session.updatedAt)}</div>
                  </Link>
                  <Button variant="outline" className="h-8 px-2" onClick={() => renameChat(session.id, session.title)} title="Rename chat">
                    <Pencil className="h-4 w-4" />
                  </Button>
                  <Button variant="outline" className="h-8 px-2 text-red-600 hover:text-red-700" onClick={() => deleteChat(session.id)} title="Delete chat">
                    <Trash2 className="h-4 w-4" />
                  </Button>
                </div>
              ))}
            </CardContent>
          </Card>
          <div className="flex min-h-0 flex-col rounded-lg border bg-card">
            <div className="flex items-center justify-between gap-3 border-b p-4">
              <div className="min-w-0">
                <div className="truncate font-semibold">{currentSession?.title || "Question answering"}</div>
              </div>
              <div className="flex shrink-0 items-center gap-2">
                <Button
                  type="button"
                  variant="outline"
                  className="h-9 px-3"
                  onClick={exportMarkdown}
                  disabled={busy || exporting || messages.length === 0}
                  title="Download this conversation as Markdown with a reference list"
                >
                  {exporting ? <Loader2 className="h-4 w-4 animate-spin" /> : <FileDown className="h-4 w-4" />}
                  <span className="hidden xl:inline">Markdown</span>
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  className="h-9 px-3"
                  onClick={exportPdf}
                  disabled={busy || messages.length === 0}
                  title="Open a printable version to save as PDF"
                >
                  <Printer className="h-4 w-4" />
                  <span className="hidden xl:inline">PDF</span>
                </Button>
                <div className="flex rounded-md border bg-background p-1">
                  <Button
                    type="button"
                    variant={!thinking ? "default" : "ghost"}
                    className="h-8 px-3"
                    onClick={() => setThinking(false)}
                    title="Fast mode"
                  >
                    <Zap className="h-4 w-4" />
                    Fast
                  </Button>
                  <Button
                    type="button"
                    variant={thinking ? "default" : "ghost"}
                    className="h-8 px-3"
                    onClick={() => setThinking(true)}
                    title="Deep mode"
                  >
                    <Brain className="h-4 w-4" />
                    Deep
                  </Button>
                </div>
              </div>
            </div>
            <div className="min-h-0 flex-1 space-y-4 overflow-auto p-4 scrollbar-thin">
              {messages.map((msg) => (
                <div key={msg.id} className={cn("max-w-[85%] rounded-lg border p-4", msg.role === "USER" ? "ml-auto bg-primary text-primary-foreground" : "bg-background")}>
                  {msg.id === streamingMessageId && streamStatus && (
                    <div className="mb-2 flex items-center gap-2 text-xs text-muted-foreground">
                      <Loader2 className="h-3.5 w-3.5 animate-spin" />
                      <span>{streamStatus}</span>
                    </div>
                  )}
                  {msg.attachments && msg.attachments.length > 0 && (
                    <div className="mb-3 flex flex-wrap gap-2">
                      {msg.attachments.map((image) => (
                        <img
                          key={image.id}
                          src={image.previewUrl}
                          alt={image.name}
                          className="h-24 w-24 rounded-md border object-cover"
                        />
                      ))}
                    </div>
                  )}
                  {msg.role === "ASSISTANT" ? (
                    <ChatMessageContent content={msg.content} sources={msg.sources} />
                  ) : (
                    <p className="whitespace-pre-wrap text-sm leading-6">{msg.content}</p>
                  )}
                  {messageWarnings[msg.id] && (
                    <div className="mt-3 flex items-start gap-2 rounded-md border border-amber-500/40 bg-amber-500/10 px-3 py-2 text-sm text-amber-800 dark:text-amber-300">
                      <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
                      <span>{messageWarnings[msg.id]}</span>
                    </div>
                  )}
                  {msg.role === "ASSISTANT" && msg.id !== streamingMessageId && !msg.local && (
                    <FeedbackControls
                      messageId={msg.id}
                      current={feedbackByMessage[msg.id]}
                      onSaved={(feedback) => setFeedbackByMessage((prev) => ({ ...prev, [feedback.messageId]: feedback }))}
                    />
                  )}
                </div>
              ))}
              <div ref={bottom} />
            </div>
            <div className="border-t p-4">
              <div
                className={cn("rounded-md", dragging && "ring-2 ring-ring")}
                onDragOver={(e) => {
                  e.preventDefault();
                  setDragging(true);
                }}
                onDragLeave={() => setDragging(false)}
                onDrop={handleDrop}
              >
                {images.length > 0 && (
                  <div className="mb-3 flex flex-wrap gap-2">
                    {images.map((image) => (
                      <div key={image.id} className="relative h-20 w-20">
                        <img src={image.previewUrl} alt={image.name} className="h-full w-full rounded-md border object-cover" />
                        <Button
                          type="button"
                          variant="outline"
                          className="absolute right-1 top-1 h-6 w-6 bg-background p-0"
                          onClick={() => removeImage(image.id)}
                          title="Remove image"
                        >
                          <X className="h-3.5 w-3.5" />
                        </Button>
                      </div>
                    ))}
                  </div>
                )}
                <div className="flex gap-3">
                  <input ref={fileInput} type="file" accept="image/*" multiple className="hidden" onChange={handleFileChange} />
                  <Button type="button" variant="outline" className="self-end px-3" onClick={() => fileInput.current?.click()} title="Attach image">
                    <ImagePlus className="h-4 w-4" />
                  </Button>
                  <Textarea
                    className="min-h-12 flex-1"
                    value={question}
                    onChange={(e) => setQuestion(e.target.value)}
                    onPaste={handlePaste}
                    onKeyDown={(e) => {
                      if (e.key === "Enter" && !e.shiftKey) {
                        e.preventDefault();
                        ask();
                      }
                    }}
                    placeholder="Ask a question..."
                  />
                  <Button onClick={ask} disabled={busy || (!question.trim() && images.length === 0)}><Send className="h-4 w-4" /></Button>
                </div>
              </div>
            </div>
          </div>
        </div>
      </AppShell>
    </Protected>
  );
}

function readImageFile(file: File): Promise<PendingImage> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => {
      const dataUrl = String(reader.result || "");
      const comma = dataUrl.indexOf(",");
      resolve({
        id: `${file.name}-${file.size}-${file.lastModified}-${crypto.randomUUID()}`,
        name: file.name || "image",
        contentType: file.type || "image/png",
        data: comma >= 0 ? dataUrl.slice(comma + 1) : dataUrl,
        previewUrl: dataUrl
      });
    };
    reader.onerror = () => reject(reader.error);
    reader.readAsDataURL(file);
  });
}

async function readChatStream(body: ReadableStream<Uint8Array>, onEvent: (event: ChatStreamEvent) => void) {
  const reader = body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    let newline;
    while ((newline = buffer.indexOf("\n")) >= 0) {
      const line = buffer.slice(0, newline).trim();
      buffer = buffer.slice(newline + 1);
      if (line) onEvent(JSON.parse(line));
    }
  }
  const tail = buffer.trim();
  if (tail) onEvent(JSON.parse(tail));
}

function statusText(status: string, fallback?: string) {
  const labels: Record<string, string> = {
    queued: "Question received",
    embedding: "Encoding question",
    searching: "Searching relevant document passages",
    reranking: "Ranking evidence",
    generating: "Generating answer"
  };
  return labels[status] || fallback || "Processing";
}

function titleFromQuestion(question: string): string {
  const normalized = question.trim().replace(/\s+/g, " ");
  const characters = Array.from(normalized);
  return characters.length > 50 ? `${characters.slice(0, 50).join("").trimEnd()}…` : normalized;
}
