"use client";

import type { FormEvent } from "react";
import { useState } from "react";
import { AppShell } from "@/components/app-shell";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Protected, useAuth } from "@/lib/auth";
import { API_BASE_URL, endpoints } from "@/lib/api";

export default function SettingsPage() {
  const { user } = useAuth();
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [passwordMessage, setPasswordMessage] = useState("");
  const [passwordError, setPasswordError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  async function changePassword(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setPasswordError("");
    setPasswordMessage("");
    if (newPassword.length < 6) {
      setPasswordError("New password must be at least 6 characters.");
      return;
    }
    if (newPassword !== confirmPassword) {
      setPasswordError("Password confirmation does not match.");
      return;
    }
    setSubmitting(true);
    try {
      await endpoints.changePassword({ currentPassword, newPassword });
      setCurrentPassword("");
      setNewPassword("");
      setConfirmPassword("");
      setPasswordMessage("Password changed successfully.");
    } catch {
      setPasswordError("Cannot change password. Check your current password.");
    } finally {
      setSubmitting(false);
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
            <CardHeader><CardTitle>Change password</CardTitle></CardHeader>
            <CardContent>
              <form className="space-y-4" onSubmit={changePassword}>
                <Input
                  placeholder="Current password"
                  type="password"
                  value={currentPassword}
                  onChange={(event) => setCurrentPassword(event.target.value)}
                  required
                />
                <Input
                  placeholder="New password"
                  type="password"
                  value={newPassword}
                  onChange={(event) => setNewPassword(event.target.value)}
                  required
                />
                <Input
                  placeholder="Confirm new password"
                  type="password"
                  value={confirmPassword}
                  onChange={(event) => setConfirmPassword(event.target.value)}
                  required
                />
                {passwordError && <div className="rounded-md border border-red-200 bg-red-50 p-3 text-sm text-red-700">{passwordError}</div>}
                {passwordMessage && <div className="rounded-md border border-green-200 bg-green-50 p-3 text-sm text-green-700">{passwordMessage}</div>}
                <Button disabled={submitting}>{submitting ? "Saving..." : "Save password"}</Button>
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
