"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { Pencil, Plus, Search, Trash2 } from "lucide-react";
import { AppShell } from "@/components/app-shell";
import { StatusBadge } from "@/components/status-badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Table, TBody, TD, TH, THead, TR } from "@/components/ui/table";
import { endpoints } from "@/lib/api";
import { Protected } from "@/lib/auth";
import { formatBytes, formatDate } from "@/lib/utils";
import type { DocumentItem, DocumentStatus } from "@/types/api";

export default function DocumentsPage() {
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [query, setQuery] = useState("");
  const [status, setStatus] = useState<DocumentStatus | "ALL">("ALL");

  useEffect(() => { endpoints.documents().then((res) => setDocuments(res.data)); }, []);

  async function renameDocument(id: number, currentTitle: string) {
    const title = window.prompt("New document name", currentTitle)?.trim();
    if (!title || title === currentTitle) return;
    const res = await endpoints.renameDocument(id, title);
    setDocuments((prev) => prev.map((doc) => doc.id === id ? res.data : doc));
  }

  async function deleteDocument(id: number) {
    if (!window.confirm("Delete this document? This cannot be undone.")) return;
    await endpoints.deleteDocument(id);
    setDocuments((prev) => prev.filter((doc) => doc.id !== id));
  }

  const filtered = useMemo(() => documents.filter((doc) => {
    const matchText = `${doc.title} ${doc.originalFilename}`.toLowerCase().includes(query.toLowerCase());
    const matchStatus = status === "ALL" || doc.status === status;
    return matchText && matchStatus;
  }), [documents, query, status]);

  return (
    <Protected>
      <AppShell>
        <div className="mb-5 flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-semibold">Documents</h1>
            <p className="text-sm text-muted-foreground">Search, filter, and inspect uploaded documents</p>
          </div>
          <Button asChild><Link href="/documents/upload"><Plus className="h-4 w-4" /> Upload</Link></Button>
        </div>
        <Card>
          <CardContent>
            <div className="mb-4 flex flex-col gap-3 md:flex-row">
              <div className="relative flex-1">
                <Search className="absolute left-3 top-3 h-4 w-4 text-muted-foreground" />
                <Input className="pl-9" placeholder="Search documents" value={query} onChange={(e) => setQuery(e.target.value)} />
              </div>
              <select className="h-10 rounded-md border bg-card px-3 text-sm" value={status} onChange={(e) => setStatus(e.target.value as DocumentStatus | "ALL")}>
                {["ALL", "UPLOADED", "PROCESSING", "READY", "FAILED"].map((s) => <option key={s}>{s}</option>)}
              </select>
            </div>
            <Table>
              <THead><TR><TH>Title</TH><TH>Status</TH><TH>Size</TH><TH>Uploaded</TH><TH>Actions</TH></TR></THead>
              <TBody>
                {filtered.map((doc) => (
                  <TR key={doc.id}>
                    <TD><Link className="font-medium text-primary" href={`/documents/${doc.id}`}>{doc.title}</Link><div className="text-xs text-muted-foreground">{doc.originalFilename}</div></TD>
                    <TD><StatusBadge status={doc.status} /></TD>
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
