"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { MessageSquare, Upload, FileText, CheckCircle2 } from "lucide-react";
import { AppShell } from "@/components/app-shell";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Protected } from "@/lib/auth";
import { endpoints } from "@/lib/api";
import type { ChatSession, DocumentItem } from "@/types/api";

export default function DashboardPage() {
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [chats, setChats] = useState<ChatSession[]>([]);

  useEffect(() => {
    endpoints.documents().then((res) => setDocuments(res.data));
    endpoints.chats().then((res) => setChats(res.data));
  }, []);

  const ready = useMemo(() => documents.filter((d) => d.status === "READY").length, [documents]);

  return (
    <Protected>
      <AppShell>
        <div className="mb-5 flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-semibold">Dashboard</h1>
            <p className="text-sm text-muted-foreground">Overview of your documents and chat sessions</p>
          </div>
          <Button asChild><Link href="/documents/upload"><Upload className="h-4 w-4" /> Upload</Link></Button>
        </div>
        <div className="grid gap-4 md:grid-cols-4">
          <Stat title="Documents" value={documents.length} icon={<FileText className="h-5 w-5" />} />
          <Stat title="Ready" value={ready} icon={<CheckCircle2 className="h-5 w-5" />} />
          <Stat title="Chats" value={chats.length} icon={<MessageSquare className="h-5 w-5" />} />
          <Stat title="Processing" value={documents.filter((d) => d.status === "PROCESSING").length} icon={<Upload className="h-5 w-5" />} />
        </div>
        <Card className="mt-5">
          <CardHeader><CardTitle>Recent documents</CardTitle></CardHeader>
          <CardContent className="space-y-3">
            {documents.slice(0, 6).map((doc) => (
              <Link key={doc.id} href={`/documents/${doc.id}`} className="flex items-center justify-between rounded-md border p-3 hover:bg-muted">
                <span className="font-medium">{doc.title}</span>
                <span className="text-xs text-muted-foreground">{doc.status}</span>
              </Link>
            ))}
          </CardContent>
        </Card>
      </AppShell>
    </Protected>
  );
}

function Stat({ title, value, icon }: { title: string; value: number; icon: React.ReactNode }) {
  return (
    <Card>
      <CardContent className="flex items-center justify-between p-5">
        <div>
          <div className="text-sm text-muted-foreground">{title}</div>
          <div className="mt-1 text-2xl font-semibold">{value}</div>
        </div>
        <div className="rounded-md bg-muted p-3 text-primary">{icon}</div>
      </CardContent>
    </Card>
  );
}
