"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { ThumbsDown, ThumbsUp } from "lucide-react";
import { AppShell } from "@/components/app-shell";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Table, TBody, TD, TH, THead, TR } from "@/components/ui/table";
import { endpoints } from "@/lib/api";
import { Protected, useAuth } from "@/lib/auth";
import { FEEDBACK_REASONS, feedbackReasonLabel } from "@/lib/feedback";
import { formatDate } from "@/lib/utils";
import type { AdminFeedback, FeedbackRating, FeedbackReason } from "@/types/api";

const selectClass = "h-10 rounded-md border bg-card px-3 text-sm outline-none focus:ring-2 focus:ring-ring";

export default function AdminFeedbackPage() {
  const { loading, user } = useAuth();
  const [items, setItems] = useState<AdminFeedback[]>([]);
  const [rating, setRating] = useState<FeedbackRating | "">("");
  const [reason, setReason] = useState<FeedbackReason | "">("");
  const [search, setSearch] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    if (loading || user?.role !== "ADMIN") return;
    setError("");
    endpoints.adminFeedback({ rating: rating || undefined, reason: reason || undefined })
      .then((res) => setItems(res.data))
      .catch(() => setError("Could not load feedback."));
  }, [loading, user?.role, rating, reason]);

  const visible = useMemo(() => {
    const query = search.trim().toLowerCase();
    if (!query) return items;
    return items.filter((item) =>
      [item.username, item.chatTitle, item.question, item.answer, item.comment]
        .some((value) => value?.toLowerCase().includes(query))
    );
  }, [items, search]);

  const summary = useMemo(() => {
    const negative = visible.filter((item) => item.rating === "DOWN");
    const counts = new Map<string, number>();
    negative.forEach((item) => counts.set(feedbackReasonLabel(item.reason), (counts.get(feedbackReasonLabel(item.reason)) ?? 0) + 1));
    const topReason = [...counts.entries()].sort((a, b) => b[1] - a[1])[0];
    return {
      total: visible.length,
      positive: visible.length - negative.length,
      negative: negative.length,
      topReason: topReason ? `${topReason[0]} (${topReason[1]})` : "-"
    };
  }, [visible]);

  return (
    <Protected adminOnly>
      <AppShell adminOnly>
        <h1 className="mb-5 text-2xl font-semibold">Answer feedback</h1>
        <div className="mb-5 grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          <SummaryCard label="Feedback shown" value={summary.total} />
          <SummaryCard label="Helpful" value={summary.positive} />
          <SummaryCard label="Problems reported" value={summary.negative} />
          <SummaryCard label="Most common problem" value={summary.topReason} />
        </div>
        <Card>
          <CardContent className="space-y-4">
            <div className="flex flex-wrap gap-3">
              <select className={selectClass} value={rating} onChange={(e) => setRating(e.target.value as FeedbackRating | "")} aria-label="Filter by rating">
                <option value="">All ratings</option>
                <option value="UP">Helpful</option>
                <option value="DOWN">Problem reported</option>
              </select>
              <select className={selectClass} value={reason} onChange={(e) => setReason(e.target.value as FeedbackReason | "")} aria-label="Filter by reason">
                <option value="">All reasons</option>
                {FEEDBACK_REASONS.map((item) => <option key={item.value} value={item.value}>{item.label}</option>)}
              </select>
              <Input
                className="max-w-sm"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search user, chat, question, answer or comment"
              />
            </div>
            {error && <div className="text-sm text-red-600">{error}</div>}
            <Table>
              <THead>
                <TR><TH>Created</TH><TH>User</TH><TH>Rating</TH><TH>Reason</TH><TH>Comment</TH><TH>Question and answer</TH><TH>Chat</TH></TR>
              </THead>
              <TBody>
                {visible.map((item) => (
                  <TR key={item.id}>
                    <TD className="whitespace-nowrap">
                      {formatDate(item.updatedAt || item.createdAt)}
                      {item.updatedAt && <div className="text-xs text-muted-foreground">edited</div>}
                    </TD>
                    <TD>{item.username}</TD>
                    <TD>
                      {item.rating === "UP" ? (
                        <Badge className="border-emerald-300 bg-emerald-50 text-emerald-700"><ThumbsUp className="mr-1 h-3 w-3" />Helpful</Badge>
                      ) : (
                        <Badge className="border-red-300 bg-red-50 text-red-700"><ThumbsDown className="mr-1 h-3 w-3" />Problem</Badge>
                      )}
                    </TD>
                    <TD>{item.rating === "DOWN" ? feedbackReasonLabel(item.reason) : "-"}</TD>
                    <TD className="max-w-xs whitespace-pre-wrap">{item.comment || "-"}</TD>
                    <TD className="max-w-md">
                      <details>
                        <summary className="cursor-pointer truncate">{item.question || "(question not found)"}</summary>
                        <div className="mt-2 max-h-64 overflow-auto whitespace-pre-wrap rounded-md bg-muted p-2 text-xs">{item.answer}</div>
                      </details>
                    </TD>
                    <TD>
                      <Link href={`/chat/${item.chatSessionId}`} className="text-primary underline-offset-4 hover:underline">
                        {item.chatTitle}
                      </Link>
                    </TD>
                  </TR>
                ))}
                {visible.length === 0 && (
                  <TR><TD colSpan={7} className="py-6 text-center text-muted-foreground">No feedback matches the current filters.</TD></TR>
                )}
              </TBody>
            </Table>
          </CardContent>
        </Card>
      </AppShell>
    </Protected>
  );
}

function SummaryCard({ label, value }: { label: string; value: string | number }) {
  return (
    <Card>
      <CardContent>
        <div className="text-xs text-muted-foreground">{label}</div>
        <div className="mt-1 truncate text-xl font-semibold">{value}</div>
      </CardContent>
    </Card>
  );
}
