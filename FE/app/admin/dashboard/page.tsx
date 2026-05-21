"use client";

import { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { AppShell } from "@/components/app-shell";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { endpoints } from "@/lib/api";
import { Protected } from "@/lib/auth";
import type { Dashboard } from "@/types/api";

export default function AdminDashboardPage() {
  const [data, setData] = useState<Dashboard | null>(null);
  useEffect(() => { endpoints.adminDashboard().then((res) => setData(res.data)); }, []);
  const chart = data ? [
    { name: "Users", value: data.users },
    { name: "Docs", value: data.documents },
    { name: "Chats", value: data.chatSessions },
    { name: "Messages", value: data.messages },
    { name: "Feedback", value: data.feedback }
  ] : [];

  return (
    <Protected adminOnly>
      <AppShell adminOnly>
        <div className="mb-5">
          <h1 className="text-2xl font-semibold">Admin dashboard</h1>
          <p className="text-sm text-muted-foreground">System-wide usage overview</p>
        </div>
        <Card>
          <CardHeader><CardTitle>System metrics</CardTitle></CardHeader>
          <CardContent className="h-96">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chart}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="name" />
                <YAxis allowDecimals={false} />
                <Tooltip />
                <Bar dataKey="value" fill="#1f5f9f" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      </AppShell>
    </Protected>
  );
}
