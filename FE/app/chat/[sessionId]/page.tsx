"use client";

import Link from "next/link";
import { ChangeEvent, ClipboardEvent, DragEvent, useEffect, useRef, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { Brain, FileText, ImagePlus, Loader2, Pencil, Send, ThumbsDown, ThumbsUp, Trash2, X, Zap } from "lucide-react";
import { AppShell } from "@/components/app-shell";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Textarea } from "@/components/ui/textarea";
import { endpoints } from "@/lib/api";
import { Protected } from "@/lib/auth";
import { cn, formatDate } from "@/lib/utils";
import type { ChatImageAttachment, ChatMessage, ChatSession, ChatSource, ChatStreamEvent } from "@/types/api";

type PendingImage = ChatImageAttachment & {
  id: string;
  previewUrl: string;
};

type DisplayMessage = ChatMessage & {
  attachments?: PendingImage[];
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
  const bottom = useRef<HTMLDivElement>(null);
  const fileInput = useRef<HTMLInputElement>(null);

  useEffect(() => {
    endpoints.chats().then((res) => setSessions(res.data));
    endpoints.messages(sessionId).then((res) => setMessages(res.data));
  }, [sessionId]);

  useEffect(() => {
    bottom.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, streamStatus]);

  const currentSession = sessions.find((session) => session.id === sessionId);

  async function renameChat(id: number, currentTitle: string) {
    const nextTitle = window.prompt("New chat title", currentTitle)?.trim();
    if (!nextTitle || nextTitle === currentTitle) return;
    const res = await endpoints.updateChat(id, nextTitle);
    setSessions((prev) => prev.map((session) => (session.id === id ? res.data : session)));
  }

  async function deleteChat(id: number) {
    if (!window.confirm("Delete this chat? This cannot be undone.")) return;
    await endpoints.deleteChat(id);
    setSessions((prev) => prev.filter((session) => session.id !== id));
    if (id === sessionId) router.push("/chat");
  }

  async function addImageFiles(files: Iterable<File>) {
    const imageFiles = Array.from(files).filter((file) => file.type.startsWith("image/"));
    if (!imageFiles.length) return;
    const next = await Promise.all(imageFiles.map(readImageFile));
    setImages((prev) => [...prev, ...next]);
  }

  function removeImage(id: string) {
    setImages((prev) => prev.filter((image) => image.id !== id));
  }

  function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    void addImageFiles(event.target.files || []);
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
    if (busy || (!question.trim() && images.length === 0)) return;
    const text = question.trim() || "Describe attached image.";
    const outgoingImages = images;
    const userId = Date.now();
    const assistantId = userId + 1;

    setQuestion("");
    setImages([]);
    setBusy(true);
    setStreamingMessageId(assistantId);
    setStreamStatus("Da nhan cau hoi");
    setMessages((prev) => [
      ...prev,
      {
        id: userId,
        role: "USER",
        content: text,
        createdAt: new Date().toISOString(),
        sources: [],
        attachments: outgoingImages,
      },
      {
        id: assistantId,
        role: "ASSISTANT",
        content: "",
        createdAt: new Date().toISOString(),
        sources: [],
      },
    ]);

    let receivedAnswer = false;
    let latestSources: ChatSource[] = [];

    try {
      const res = await endpoints.askStream(
        sessionId,
        text,
        thinking,
        outgoingImages.map(({ name, contentType, data }) => ({ name, contentType, data }))
      );
      if (!res.ok || !res.body) throw new Error(`Stream failed: ${res.status}`);

      await readChatStream(res.body, (event) => {
        if (event.type === "status") {
          setStreamStatus(statusText(event.status, event.message));
          return;
        }

        if (event.type === "token") {
          if (event.text) receivedAnswer = true;
          setStreamStatus("LLM dang tra loi");
          setMessages((prev) => prev.map((msg) => (msg.id === assistantId ? { ...msg, content: msg.content + event.text } : msg)));
          return;
        }

        if (event.type === "sources") {
          latestSources = event.sources || [];
          setMessages((prev) => prev.map((msg) => (msg.id === assistantId ? { ...msg, sources: event.sources || [] } : msg)));
          return;
        }

        if (event.type === "message") {
          setMessages((prev) =>
            prev.map((msg) => {
              if (msg.id !== assistantId) return msg;
              const sources = event.message.sources && event.message.sources.length > 0 ? event.message.sources : latestSources;
              return { ...event.message, sources };
            })
          );
          return;
        }

        if (event.type === "error") {
          throw new Error(event.error);
        }
      });
    } catch {
      if (!receivedAnswer) {
        setMessages((prev) => [
          ...prev.filter((msg) => msg.id !== assistantId),
          {
            id: assistantId,
            role: "ASSISTANT",
            content: "Khong the ket noi AI service. Vui long kiem tra backend va BEAI roi thu lai.",
            createdAt: new Date().toISOString(),
            sources: [],
          },
        ]);
      }
    } finally {
      setBusy(false);
      setStreamingMessageId(null);
      setStreamStatus("");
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
              <div className="flex rounded-md border bg-background p-1">
                <Button type="button" variant={!thinking ? "default" : "ghost"} className="h-8 px-3" onClick={() => setThinking(false)} title="Fast mode">
                  <Zap className="h-4 w-4" />
                  Fast
                </Button>
                <Button type="button" variant={thinking ? "default" : "ghost"} className="h-8 px-3" onClick={() => setThinking(true)} title="Deep mode">
                  <Brain className="h-4 w-4" />
                  Deep
                </Button>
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
                        <img key={image.id} src={image.previewUrl} alt={image.name} className="h-24 w-24 rounded-md border object-cover" />
                      ))}
                    </div>
                  )}
                  <p className="whitespace-pre-wrap text-sm leading-6">{msg.content}</p>
                  {msg.role === "ASSISTANT" && msg.sources && msg.sources.length > 0 && <CitationSources sources={msg.sources} />}
                  {msg.role === "ASSISTANT" && msg.id !== streamingMessageId && (
                    <div className="mt-3 flex gap-2">
                      <Button variant="outline" className="h-8 px-2" onClick={() => endpoints.feedback(msg.id, "UP")} title="Good answer">
                        <ThumbsUp className="h-4 w-4" />
                      </Button>
                      <Button variant="outline" className="h-8 px-2" onClick={() => endpoints.feedback(msg.id, "DOWN")} title="Bad answer">
                        <ThumbsDown className="h-4 w-4" />
                      </Button>
                    </div>
                  )}
                </div>
              ))}
              <div ref={bottom} />
            </div>

            <div className="border-t p-4">
              <div className={cn("rounded-md", dragging && "ring-2 ring-ring")} onDragOver={(event) => {
                event.preventDefault();
                setDragging(true);
              }} onDragLeave={() => setDragging(false)} onDrop={handleDrop}>
                {images.length > 0 && (
                  <div className="mb-3 flex flex-wrap gap-2">
                    {images.map((image) => (
                      <div key={image.id} className="relative h-20 w-20">
                        <img src={image.previewUrl} alt={image.name} className="h-full w-full rounded-md border object-cover" />
                        <Button type="button" variant="outline" className="absolute right-1 top-1 h-6 w-6 bg-background p-0" onClick={() => removeImage(image.id)} title="Remove image">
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
                    onChange={(event) => setQuestion(event.target.value)}
                    onPaste={handlePaste}
                    onKeyDown={(event) => {
                      if (event.key === "Enter" && !event.shiftKey) {
                        event.preventDefault();
                        void ask();
                      }
                    }}
                    placeholder="Nhap cau hoi..."
                  />
                  <Button onClick={ask} disabled={busy || (!question.trim() && images.length === 0)}>
                    <Send className="h-4 w-4" />
                  </Button>
                </div>
              </div>
            </div>
          </div>
        </div>
      </AppShell>
    </Protected>
  );
}

function CitationSources({ sources }: { sources: ChatSource[] }) {
  const visibleSources = sources.filter((source) => source.documentId);
  if (visibleSources.length === 0) return null;

  return (
    <div className="mt-3 flex flex-wrap gap-2">
      {visibleSources.map((source, index) => (
        <Link
          key={`${source.documentId}-${source.chunkId || source.chunkIndex || index}`}
          href={citationHref(source)}
          className="inline-flex max-w-full items-center gap-2 rounded-md border bg-card px-2.5 py-1.5 text-xs text-card-foreground hover:bg-muted"
          title={source.quote || source.excerpt || "Open source"}
        >
          <FileText className="h-3.5 w-3.5 shrink-0" />
          <span className="truncate">
            Source {index + 1}
            {source.pageNumber ? `, page ${source.pageNumber}` : ""}
          </span>
        </Link>
      ))}
    </div>
  );
}

function citationHref(source: ChatSource) {
  const params = new URLSearchParams();
  if (source.pageNumber) params.set("page", String(source.pageNumber));
  if (source.chunkIndex != null) params.set("chunk", String(source.chunkIndex));
  const quote = source.quote || source.excerpt || "";
  if (quote) params.set("quote", quote);
  const suffix = params.toString();
  return `/documents/${source.documentId}${suffix ? `?${suffix}` : ""}`;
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
        previewUrl: dataUrl,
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
    buffer += decoder.decode(value || new Uint8Array(), { stream: !done });

    let newline = buffer.indexOf("\n");
    while (newline >= 0) {
      const line = buffer.slice(0, newline).trim();
      buffer = buffer.slice(newline + 1);
      if (line) onEvent(JSON.parse(line));
      newline = buffer.indexOf("\n");
    }

    if (done) break;
  }

  const tail = buffer.trim();
  if (tail) onEvent(JSON.parse(tail));
}

function statusText(status?: string, fallback?: string) {
  const labels: Record<string, string> = {
    queued: "Da nhan cau hoi",
    embedding: "Dang ma hoa cau hoi",
    searching: "Dang tim doan tai lieu lien quan",
    reranking: "Dang xep hang bang chung",
    generating: "LLM dang tra loi",
  };
  return (status ? labels[status] : undefined) || fallback || "Dang xu ly";
}
