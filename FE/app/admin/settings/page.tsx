"use client";

import { AppShell } from "@/components/app-shell";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Protected } from "@/lib/auth";
import { API_BASE_URL } from "@/lib/api";

export default function AdminSettingsPage() {
  return (
    <Protected adminOnly>
      <AppShell adminOnly>
        <div className="mb-5">
          <h1 className="text-2xl font-semibold">Admin settings</h1>
          <p className="text-sm text-muted-foreground">Runtime service endpoints</p>
        </div>
        <Card>
          <CardHeader><CardTitle>Backend integration</CardTitle></CardHeader>
          <CardContent className="grid gap-4 md:grid-cols-2">
            <Input readOnly value={API_BASE_URL} />
            <Input readOnly value="AI service is called by Spring Boot backend" />
          </CardContent>
        </Card>
      </AppShell>
    </Protected>
  );
}
