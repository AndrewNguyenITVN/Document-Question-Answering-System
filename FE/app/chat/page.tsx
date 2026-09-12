"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { MessageSquarePlus, Pencil, Trash2 } from "lucide-react";
import { AppShell } from "@/components/app-shell";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { endpoints } from "@/lib/api";
import { Protected } from "@/lib/auth";
import { formatDate } from "@/lib/utils";
import type { ChatSession, DocumentItem } from "@/types/api";

export default function ChatPage() {
  const router = useRouter();
  const [sessions, setSessions] = useState<ChatSession[]>([]);
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [selected, setSelected] = useState<number[]>([]);
  const [title, setTitle] = useState("");

  useEffect(() => {
    endpoints.chats().then((res) => setSessions(res.data));
    endpoints.documents().then((res) => setDocuments(res.data.filter((d) => d.status === "READY")));
  }, []);

  async function create() {
    const res = await endpoints.createChat({ title: title.trim(), documentIds: selected });
    router.push(`/chat/${res.data.id}`);
  }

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
  }

  return (
    <Protected>
      <AppShell>
        <div className="mb-5">
          <h1 className="text-2xl font-semibold">Chat</h1>
          <p className="text-sm text-muted-foreground">Create sessions with or without selected documents</p>
        </div>
        <div className="grid gap-5 lg:grid-cols-[360px_1fr]">
          <Card>
            <CardHeader><CardTitle>New session</CardTitle></CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-2">
                <Input
                  value={title}
                  onChange={(event) => setTitle(event.target.value)}
                  placeholder="Tên đoạn chat (không bắt buộc)"
                  maxLength={255}
                />
                <p className="text-xs text-muted-foreground">Nếu để trống, tên sẽ được tạo tự động từ câu hỏi đầu tiên.</p>
              </div>
              <div className="max-h-80 space-y-2 overflow-auto">
                {documents.map((doc) => (
                  <label key={doc.id} className="flex items-start gap-3 rounded-md border p-3 text-sm">
                    <input
                      type="checkbox"
                      checked={selected.includes(doc.id)}
                      onChange={(e) => setSelected(e.target.checked ? [...selected, doc.id] : selected.filter((id) => id !== doc.id))}
                    />
                    <span><span className="font-medium">{doc.title}</span><span className="block text-xs text-muted-foreground">{doc.originalFilename}</span></span>
                  </label>
                ))}
              </div>
              <Button onClick={create}><MessageSquarePlus className="h-4 w-4" /> Create</Button>
            </CardContent>
          </Card>
          <Card>
            <CardHeader><CardTitle>Chat history</CardTitle></CardHeader>
            <CardContent className="space-y-2">
              {sessions.map((session) => (
                <div key={session.id} className="flex items-center gap-2 rounded-md border p-3">
                  <Link href={`/chat/${session.id}`} className="min-w-0 flex-1 hover:text-primary">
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
        </div>
      </AppShell>
    </Protected>
  );
}
