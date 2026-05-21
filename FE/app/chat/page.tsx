"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { MessageSquarePlus } from "lucide-react";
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
  const [title, setTitle] = useState("Phiên hỏi đáp mới");

  useEffect(() => {
    endpoints.chats().then((res) => setSessions(res.data));
    endpoints.documents().then((res) => setDocuments(res.data.filter((d) => d.status === "READY")));
  }, []);

  async function create() {
    const res = await endpoints.createChat({ title, documentIds: selected });
    router.push(`/chat/${res.data.id}`);
  }

  return (
    <Protected>
      <AppShell>
        <div className="mb-5">
          <h1 className="text-2xl font-semibold">Chat</h1>
          <p className="text-sm text-muted-foreground">Create sessions and ask questions across selected documents</p>
        </div>
        <div className="grid gap-5 lg:grid-cols-[360px_1fr]">
          <Card>
            <CardHeader><CardTitle>New session</CardTitle></CardHeader>
            <CardContent className="space-y-4">
              <Input value={title} onChange={(e) => setTitle(e.target.value)} />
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
              <Button onClick={create} disabled={!title || selected.length === 0}><MessageSquarePlus className="h-4 w-4" /> Create</Button>
            </CardContent>
          </Card>
          <Card>
            <CardHeader><CardTitle>Chat history</CardTitle></CardHeader>
            <CardContent className="space-y-2">
              {sessions.map((session) => (
                <Link key={session.id} href={`/chat/${session.id}`} className="block rounded-md border p-3 hover:bg-muted">
                  <div className="font-medium">{session.title}</div>
                  <div className="text-xs text-muted-foreground">{formatDate(session.updatedAt)}</div>
                </Link>
              ))}
            </CardContent>
          </Card>
        </div>
      </AppShell>
    </Protected>
  );
}
