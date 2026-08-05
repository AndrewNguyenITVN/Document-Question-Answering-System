"use client";

import { useEffect, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { AppShell } from "@/components/app-shell";
import { Card, CardContent } from "@/components/ui/card";
import { Table, TBody, TD, TH, THead, TR } from "@/components/ui/table";
import { endpoints } from "@/lib/api";
import { Protected, useAuth } from "@/lib/auth";
import { formatDate } from "@/lib/utils";
import type { AiLog } from "@/types/api";

export default function AdminAiLogsPage() {
  const { loading, user } = useAuth();
  const [logs, setLogs] = useState<AiLog[]>([]);
  useEffect(() => {
    if (loading || user?.role !== "ADMIN") return;
    endpoints.adminAiLogs().then((res) => setLogs(res.data));
  }, [loading, user?.role]);
  return (
    <Protected adminOnly>
      <AppShell adminOnly>
        <h1 className="mb-5 text-2xl font-semibold">AI processing logs</h1>
        <Card>
          <CardContent>
            <Table>
              <THead><TR><TH>Operation</TH><TH>Status</TH><TH>Document</TH><TH>Chat</TH><TH>Duration</TH><TH>Created</TH><TH>Error</TH></TR></THead>
              <TBody>
                {logs.map((log) => (
                  <TR key={log.id}>
                    <TD>{log.operation}</TD>
                    <TD><Badge className={log.status === "SUCCESS" ? "border-emerald-300 bg-emerald-50 text-emerald-700" : "border-red-300 bg-red-50 text-red-700"}>{log.status}</Badge></TD>
                    <TD>{log.documentId || "-"}</TD>
                    <TD>{log.chatSessionId || "-"}</TD>
                    <TD>{log.durationMs ? `${log.durationMs} ms` : "-"}</TD>
                    <TD>{formatDate(log.createdAt)}</TD>
                    <TD className="max-w-xs truncate text-red-700">{log.errorMessage || "-"}</TD>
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
