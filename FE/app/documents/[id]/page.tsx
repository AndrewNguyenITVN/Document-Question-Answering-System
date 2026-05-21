"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { AppShell } from "@/components/app-shell";
import { StatusBadge } from "@/components/status-badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { endpoints } from "@/lib/api";
import { Protected } from "@/lib/auth";
import { formatBytes, formatDate } from "@/lib/utils";
import type { Chunk, DocumentItem } from "@/types/api";

export default function DocumentDetailPage() {
  const params = useParams<{ id: string }>();
  const id = Number(params.id);
  const [doc, setDoc] = useState<DocumentItem | null>(null);
  const [chunks, setChunks] = useState<Chunk[]>([]);

  useEffect(() => {
    endpoints.document(id).then((res) => setDoc(res.data));
    endpoints.chunks(id).then((res) => setChunks(res.data));
  }, [id]);

  return (
    <Protected>
      <AppShell>
        <div className="mb-5">
          <h1 className="text-2xl font-semibold">{doc?.title || "Document"}</h1>
          <p className="text-sm text-muted-foreground">{doc?.originalFilename}</p>
        </div>
        {doc && (
          <div className="grid gap-5 lg:grid-cols-[320px_1fr]">
            <Card>
              <CardHeader><CardTitle>Metadata</CardTitle></CardHeader>
              <CardContent className="space-y-3 text-sm">
                <div className="flex justify-between"><span>Status</span><StatusBadge status={doc.status} /></div>
                <div className="flex justify-between"><span>Size</span><span>{formatBytes(doc.sizeBytes)}</span></div>
                <div className="flex justify-between"><span>Uploaded</span><span>{formatDate(doc.createdAt)}</span></div>
                {doc.failureReason && <div className="rounded-md border border-red-200 bg-red-50 p-3 text-red-700">{doc.failureReason}</div>}
              </CardContent>
            </Card>
            <Card>
              <CardHeader><CardTitle>OCR chunks</CardTitle></CardHeader>
              <CardContent className="max-h-[70vh] space-y-3 overflow-auto scrollbar-thin">
                {chunks.map((chunk) => (
                  <div id={`chunk-${chunk.chunkIndex}`} key={chunk.id} className="rounded-md border p-3">
                    <div className="mb-2 text-xs font-medium text-muted-foreground">Page {chunk.pageNumber || "-"} · Chunk {chunk.chunkIndex}</div>
                    {chunk.layoutType && <div className="mb-2 text-xs text-muted-foreground">Layout: {chunk.layoutType} · Tokens: {chunk.tokenCount || "-"}</div>}
                    <p className="whitespace-pre-wrap text-sm leading-6">{chunk.content}</p>
                  </div>
                ))}
              </CardContent>
            </Card>
          </div>
        )}
      </AppShell>
    </Protected>
  );
}
