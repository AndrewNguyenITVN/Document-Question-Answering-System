"use client";

import { FormEvent, useState } from "react";
import { AppShell } from "@/components/app-shell";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Protected, useAuth } from "@/lib/auth";
import { API_BASE_URL, endpoints } from "@/lib/api";

function errorMessage(error: unknown) {
  if (typeof error === "object" && error && "response" in error) {
    const response = (error as { response?: { data?: { message?: string } } }).response;
    if (response?.data?.message) return response.data.message;
  }
  return "Không thể cập nhật mật khẩu.";
}

export default function SettingsPage() {
  const { user } = useAuth();
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [saving, setSaving] = useState(false);

  async function submitPassword(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setMessage("");
    if (password !== confirmPassword) {
      setError("Mật khẩu nhập lại không khớp.");
      return;
    }
    setSaving(true);
    try {
      await endpoints.updatePassword(password);
      setPassword("");
      setConfirmPassword("");
      setMessage("Đã đổi mật khẩu.");
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setSaving(false);
    }
  }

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
            <CardHeader><CardTitle>Đổi mật khẩu</CardTitle></CardHeader>
            <CardContent>
              <form className="space-y-4" onSubmit={submitPassword}>
                <Input
                  minLength={6}
                  placeholder="Mật khẩu mới"
                  required
                  type="password"
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                />
                <Input
                  minLength={6}
                  placeholder="Nhập lại mật khẩu mới"
                  required
                  type="password"
                  value={confirmPassword}
                  onChange={(event) => setConfirmPassword(event.target.value)}
                />
                {(error || message) && (
                  <div className={error ? "rounded-md border border-red-200 bg-red-50 p-3 text-sm text-red-700" : "rounded-md border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-700"}>
                    {error || message}
                  </div>
                )}
                <Button disabled={saving}>Cập nhật mật khẩu</Button>
              </form>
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
