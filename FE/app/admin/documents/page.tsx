"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { AppShell } from "@/components/app-shell";
import { StatusBadge } from "@/components/status-badge";
import { Card, CardContent } from "@/components/ui/card";
import { Table, TBody, TD, TH, THead, TR } from "@/components/ui/table";
import { endpoints } from "@/lib/api";
import { Protected } from "@/lib/auth";
import { formatBytes, formatDate } from "@/lib/utils";
import type { DocumentItem } from "@/types/api";

export default function AdminDocumentsPage() {
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  useEffect(() => { endpoints.documents().then((res) => setDocuments(res.data)); }, []);
  return (
    <Protected adminOnly>
      <AppShell adminOnly>
        <h1 className="mb-5 text-2xl font-semibold">All documents</h1>
        <Card>
          <CardContent>
            <Table>
              <THead><TR><TH>Document</TH><TH>Status</TH><TH>Size</TH><TH>Created</TH></TR></THead>
              <TBody>
                {documents.map((doc) => (
                  <TR key={doc.id}>
                    <TD><Link className="font-medium text-primary" href={`/documents/${doc.id}`}>{doc.title}</Link><div className="text-xs text-muted-foreground">{doc.originalFilename}</div></TD>
                    <TD><StatusBadge status={doc.status} /></TD>
                    <TD>{formatBytes(doc.sizeBytes)}</TD>
                    <TD>{formatDate(doc.createdAt)}</TD>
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
