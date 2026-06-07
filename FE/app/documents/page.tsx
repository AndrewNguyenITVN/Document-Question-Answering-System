"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { Pencil, Plus, Search, Trash2 } from "lucide-react";
import { AppShell } from "@/components/app-shell";
import DocumentProgress from "@/components/document-progress";
import { StatusBadge } from "@/components/status-badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Table, TBody, TD, TH, THead, TR } from "@/components/ui/table";
import { endpoints } from "@/lib/api";
import { Protected } from "@/lib/auth";
import { formatBytes, formatDate } from "@/lib/utils";
import type { DocumentItem, DocumentStatus } from "@/types/api";

const PROCESSING_STATUSES: DocumentStatus[] = ["PROCESSING", "OCR_COMPLETED", "EMBEDDING_COMPLETED"];

export default function DocumentsPage() {
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [query, setQuery] = useState("");
  const [status, setStatus] = useState<DocumentStatus | "ALL">("ALL");

  useEffect(() => {
    refreshDocuments();
  }, []);

  useEffect(() => {
    if (!documents.some((doc) => PROCESSING_STATUSES.includes(doc.status))) return;
    const timer = window.setInterval(refreshDocuments, 3000);
    return () => window.clearInterval(timer);
  }, [documents]);

  async function refreshDocuments() {
    const res = await endpoints.documents();
    setDocuments(res.data);
  }

  async function renameDocument(id: number, currentTitle: string) {
    const title = window.prompt("New document name", currentTitle)?.trim();
    if (!title || title === currentTitle) return;
    const res = await endpoints.renameDocument(id, title);
    setDocuments((prev) => prev.map((doc) => (doc.id === id ? res.data : doc)));
  }

  async function deleteDocument(id: number) {
    if (!window.confirm("Delete this document? This cannot be undone.")) return;
    await endpoints.deleteDocument(id);
    setDocuments((prev) => prev.filter((doc) => doc.id !== id));
  }

  const filtered = useMemo(() => {
    const normalized = query.trim().toLowerCase();
    return documents.filter((doc) => {
      const matchesQuery = !normalized || doc.title.toLowerCase().includes(normalized) || doc.originalFilename.toLowerCase().includes(normalized);
      const matchesStatus = status === "ALL" || doc.status === status;
      return matchesQuery && matchesStatus;
    });
  }, [documents, query, status]);

  return (
    <Protected>
      <AppShell>
        <div className="mb-5 flex items-center justify-between gap-3">
          <div>
            <h1 className="text-2xl font-semibold">Documents</h1>
            <p className="text-sm text-muted-foreground">Manage uploaded files and processing status</p>
          </div>
          <Button asChild>
            <Link href="/documents/upload">
              <Plus className="h-4 w-4" />
              Upload
            </Link>
          </Button>
        </div>

        <Card>
          <CardContent className="space-y-4">
            <div className="flex flex-col gap-3 md:flex-row md:items-center">
              <div className="relative flex-1">
                <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-muted-foreground" />
                <Input className="pl-9" placeholder="Search documents" value={query} onChange={(event) => setQuery(event.target.value)} />
              </div>
              <select
                className="h-10 rounded-md border bg-background px-3 text-sm"
                value={status}
                onChange={(event) => setStatus(event.target.value as DocumentStatus | "ALL")}
              >
                <option value="ALL">All statuses</option>
                <option value="PROCESSING">Processing</option>
                <option value="READY">Ready</option>
                <option value="FAILED">Failed</option>
              </select>
            </div>

            <Table>
              <THead>
                <TR>
                  <TH>Document</TH>
                  <TH>Status</TH>
                  <TH>Size</TH>
                  <TH>Created</TH>
                  <TH className="w-28">Actions</TH>
                </TR>
              </THead>
              <TBody>
                {filtered.map((doc) => (
                  <TR key={doc.id}>
                    <TD>
                      <Link href={`/documents/${doc.id}`} className="font-medium hover:underline">
                        {doc.title}
                      </Link>
                      <div className="mt-1 text-xs text-muted-foreground">{doc.originalFilename}</div>
                    </TD>
                    <TD className="min-w-52">
                      <div className="space-y-2">
                        <StatusBadge status={doc.status} />
                        <DocumentProgress document={doc} />
                      </div>
                    </TD>
                    <TD>{formatBytes(doc.sizeBytes)}</TD>
                    <TD>{formatDate(doc.createdAt)}</TD>
                    <TD>
                      <div className="flex gap-2">
                        <Button variant="outline" className="h-8 px-2" onClick={() => renameDocument(doc.id, doc.title)} title="Rename document">
                          <Pencil className="h-4 w-4" />
                        </Button>
                        <Button variant="outline" className="h-8 px-2 text-red-600 hover:text-red-700" onClick={() => deleteDocument(doc.id)} title="Delete document">
                          <Trash2 className="h-4 w-4" />
                        </Button>
                      </div>
                    </TD>
                  </TR>
                ))}
              </TBody>
            </Table>
          </CardContent>
        </Card>
      </AppShell>
    </Protected>
  );
}
