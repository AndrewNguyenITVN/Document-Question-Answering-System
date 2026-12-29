"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { UploadCloud } from "lucide-react";
import { AppShell } from "@/components/app-shell";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { endpoints } from "@/lib/api";
import { Protected } from "@/lib/auth";

export default function UploadPage() {
  const router = useRouter();
  const [file, setFile] = useState<File | null>(null);
  const [title, setTitle] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit() {
    if (!file) return;
    setBusy(true);
    const form = new FormData();
    form.append("file", file);
    if (title) form.append("title", title);
    const res = await endpoints.uploadDocument(form);
    router.push(`/documents/${res.data.id}`);
  }

  return (
    <Protected>
      <AppShell>
        <div className="mb-5">
          <h1 className="text-2xl font-semibold">Upload document</h1>
          <p className="text-sm text-muted-foreground">PDF, Markdown, and image files will be processed by the AI service</p>
        </div>
        <Card>
          <CardHeader><CardTitle>New document</CardTitle></CardHeader>
          <CardContent className="space-y-4">
            <Input placeholder="Document title" value={title} onChange={(e) => setTitle(e.target.value)} />
            <label
              className="flex min-h-56 cursor-pointer flex-col items-center justify-center rounded-lg border border-dashed bg-card p-8 text-center hover:bg-muted"
              onDragOver={(e) => e.preventDefault()}
              onDrop={(e) => {
                e.preventDefault();
                setFile(e.dataTransfer.files[0] || null);
              }}
            >
              <UploadCloud className="mb-3 h-10 w-10 text-primary" />
              <div className="font-medium">{file ? file.name : "Drop file here or click to browse"}</div>
              <div className="mt-1 text-sm text-muted-foreground">PDF, Markdown (.md), PNG, JPG, JPEG</div>
              <input className="hidden" type="file" accept=".pdf,.md,.markdown,text/markdown,image/*" onChange={(e) => setFile(e.target.files?.[0] || null)} />
            </label>
            <Button onClick={submit} disabled={!file || busy}>{busy ? "Uploading..." : "Upload and process"}</Button>
          </CardContent>
        </Card>
      </AppShell>
    </Protected>
  );
}
