"use client";

import { AppShell } from "@/components/app-shell";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Protected, useAuth } from "@/lib/auth";
import { API_BASE_URL } from "@/lib/api";

export default function SettingsPage() {
  const { user } = useAuth();
  return (
    <Protected>
      <AppShell>
        <div className="mb-5">
          <h1 className="text-2xl font-semibold">Settings</h1>
          <p className="text-sm text-muted-foreground">Account and API configuration</p>
        </div>
        <div className="grid gap-5 lg:grid-cols-2">
          <Card>
            <CardHeader><CardTitle>Profile</CardTitle></CardHeader>
            <CardContent className="space-y-4">
              <Input readOnly value={user?.username || ""} />
              <Input readOnly value={user?.email || ""} />
              <Input readOnly value={user?.role || ""} />
            </CardContent>
          </Card>
          <Card>
            <CardHeader><CardTitle>Client configuration</CardTitle></CardHeader>
            <CardContent className="space-y-4">
              <Input readOnly value={API_BASE_URL} />
            </CardContent>
          </Card>
        </div>
      </AppShell>
    </Protected>
  );
}
