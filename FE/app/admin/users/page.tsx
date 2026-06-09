"use client";

import type { FormEvent } from "react";
import { useEffect, useState } from "react";
import { Edit2, Lock, Plus, Shield, Trash2, Unlock, User as UserIcon, X } from "lucide-react";
import { AppShell } from "@/components/app-shell";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Table, TBody, TD, TH, THead, TR } from "@/components/ui/table";
import { endpoints } from "@/lib/api";
import { Protected, useAuth } from "@/lib/auth";
import { formatDate } from "@/lib/utils";
import type { CreateUserPayload, Role, UpdateUserPayload, User } from "@/types/api";

type UserForm = {
  username: string;
  email: string;
  password: string;
  role: Role;
  enabled: boolean;
};

const emptyForm: UserForm = {
  username: "",
  email: "",
  password: "",
  role: "USER",
  enabled: true
};

function errorMessage(error: unknown, fallback: string) {
  if (typeof error === "object" && error && "response" in error) {
    const response = (error as { response?: { data?: { message?: string } } }).response;
    if (response?.data?.message) return response.data.message;
  }
  return fallback;
}

export default function AdminUsersPage() {
  const { loading: authLoading, user: currentUser } = useAuth();
  const [users, setUsers] = useState<User[]>([]);
  const [createForm, setCreateForm] = useState<UserForm>(emptyForm);
  const [editingUser, setEditingUser] = useState<User | null>(null);
  const [editForm, setEditForm] = useState<UserForm>(emptyForm);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  async function load() {
    setLoading(true);
    try {
      const res = await endpoints.adminUsers();
      setUsers(res.data);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (authLoading) return;
    if (currentUser?.role === "ADMIN") {
      load();
    } else {
      setLoading(false);
    }
  }, [authLoading, currentUser?.role]);

  function startEdit(user: User) {
    setEditingUser(user);
    setEditForm({
      username: user.username,
      email: user.email,
      password: "",
      role: user.role,
      enabled: user.enabled
    });
    setError("");
    setMessage("");
  }

  async function createUser(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setMessage("");
    setSubmitting(true);
    try {
      const payload: CreateUserPayload = { ...createForm };
      await endpoints.createUser(payload);
      setCreateForm(emptyForm);
      setMessage("User created.");
      await load();
    } catch (err) {
      setError(errorMessage(err, "Cannot create user. Username or email may already exist."));
    } finally {
      setSubmitting(false);
    }
  }

  async function saveEdit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!editingUser) return;
    setError("");
    setMessage("");
    setSubmitting(true);
    try {
      const payload: UpdateUserPayload = {
        username: editForm.username,
        email: editForm.email,
        role: editForm.role,
        enabled: editForm.enabled
      };
      if (editForm.password.trim()) payload.password = editForm.password;
      await endpoints.updateUser(editingUser.id, payload);
      setEditingUser(null);
      setMessage("User updated.");
      await load();
    } catch (err) {
      setError(errorMessage(err, "Cannot update user. Check duplicates or admin account rules."));
    } finally {
      setSubmitting(false);
    }
  }

  async function setEnabled(user: User, enabled: boolean) {
    setError("");
    setMessage("");
    try {
      if (enabled) await endpoints.unlockUser(user.id);
      else await endpoints.lockUser(user.id);
      setMessage(enabled ? "User unlocked." : "User locked.");
      await load();
    } catch (err) {
      setError(errorMessage(err, "Cannot change account status."));
    }
  }

  async function setRole(user: User, role: Role) {
    setError("");
    setMessage("");
    try {
      await endpoints.setUserRole(user.id, role);
      setMessage("Role updated.");
      await load();
    } catch (err) {
      setError(errorMessage(err, "Cannot change role. At least one enabled admin is required."));
    }
  }

  async function deleteUser(user: User) {
    if (!confirm(`Delete account ${user.username}?`)) return;
    setError("");
    setMessage("");
    try {
      await endpoints.deleteUser(user.id);
      setMessage("User deleted.");
      if (editingUser?.id === user.id) setEditingUser(null);
      await load();
    } catch (err) {
      setError(errorMessage(err, "Cannot delete user."));
    }
  }

  return (
    <Protected adminOnly>
      <AppShell adminOnly>
        <div className="mb-5">
          <h1 className="text-2xl font-semibold">User management</h1>
          <p className="text-sm text-muted-foreground">Create accounts, assign roles, lock access, and maintain users.</p>
        </div>

        <div className="grid gap-5 xl:grid-cols-[360px_1fr]">
          <Card>
            <CardHeader><CardTitle>Create user</CardTitle></CardHeader>
            <CardContent>
              <form className="space-y-4" onSubmit={createUser}>
                <Input
                  placeholder="Username"
                  value={createForm.username}
                  onChange={(event) => setCreateForm((form) => ({ ...form, username: event.target.value }))}
                  required
                  minLength={3}
                />
                <Input
                  placeholder="Email"
                  type="email"
                  value={createForm.email}
                  onChange={(event) => setCreateForm((form) => ({ ...form, email: event.target.value }))}
                  required
                />
                <Input
                  placeholder="Password"
                  type="password"
                  minLength={6}
                  value={createForm.password}
                  onChange={(event) => setCreateForm((form) => ({ ...form, password: event.target.value }))}
                  required
                />
                <select
                  className="h-10 w-full rounded-md border bg-card px-3 text-sm outline-none focus:ring-2 focus:ring-ring"
                  value={createForm.role}
                  onChange={(event) => setCreateForm((form) => ({ ...form, role: event.target.value as Role }))}
                >
                  <option value="USER">User</option>
                  <option value="ADMIN">Admin</option>
                </select>
                <label className="flex items-center gap-2 text-sm">
                  <input
                    type="checkbox"
                    checked={createForm.enabled}
                    onChange={(event) => setCreateForm((form) => ({ ...form, enabled: event.target.checked }))}
                  />
                  Enabled
                </label>
                <Button className="w-full" disabled={submitting}>
                  <Plus className="h-4 w-4" />
                  Create user
                </Button>
              </form>
            </CardContent>
          </Card>

          <div className="space-y-5">
            {(error || message) && (
              <div className={error ? "rounded-md border border-red-200 bg-red-50 p-3 text-sm text-red-700" : "rounded-md border border-green-200 bg-green-50 p-3 text-sm text-green-700"}>
                {error || message}
              </div>
            )}

            {editingUser && (
              <Card>
                <CardHeader><CardTitle>Edit {editingUser.username}</CardTitle></CardHeader>
                <CardContent>
                  <form className="grid gap-3 lg:grid-cols-2" onSubmit={saveEdit}>
                    <Input
                      placeholder="Username"
                      value={editForm.username}
                      onChange={(event) => setEditForm((form) => ({ ...form, username: event.target.value }))}
                      required
                      minLength={3}
                    />
                    <Input
                      placeholder="Email"
                      type="email"
                      value={editForm.email}
                      onChange={(event) => setEditForm((form) => ({ ...form, email: event.target.value }))}
                      required
                    />
                    <Input
                      placeholder="New password (optional)"
                      type="password"
                      minLength={6}
                      value={editForm.password}
                      onChange={(event) => setEditForm((form) => ({ ...form, password: event.target.value }))}
                    />
                    <select
                      className="h-10 w-full rounded-md border bg-card px-3 text-sm outline-none focus:ring-2 focus:ring-ring"
                      value={editForm.role}
                      onChange={(event) => setEditForm((form) => ({ ...form, role: event.target.value as Role }))}
                    >
                      <option value="USER">User</option>
                      <option value="ADMIN">Admin</option>
                    </select>
                    <label className="flex h-10 items-center gap-2 text-sm">
                      <input
                        type="checkbox"
                        checked={editForm.enabled}
                        onChange={(event) => setEditForm((form) => ({ ...form, enabled: event.target.checked }))}
                      />
                      Enabled
                    </label>
                    <div className="flex gap-2 lg:justify-end">
                      <Button type="button" variant="outline" onClick={() => setEditingUser(null)}>
                        <X className="h-4 w-4" />
                        Cancel
                      </Button>
                      <Button disabled={submitting}>
                        <Edit2 className="h-4 w-4" />
                        Save
                      </Button>
                    </div>
                  </form>
                </CardContent>
              </Card>
            )}

            <Card>
              <CardContent className="overflow-x-auto">
                <Table>
                  <THead>
                    <TR><TH>User</TH><TH>Role</TH><TH>Status</TH><TH>Created</TH><TH>Actions</TH></TR>
                  </THead>
                  <TBody>
                    {loading && (
                      <TR><TD colSpan={5}>Loading users...</TD></TR>
                    )}
                    {!loading && users.length === 0 && (
                      <TR><TD colSpan={5}>No users found.</TD></TR>
                    )}
                    {users.map((user) => {
                      const isSelf = user.id === currentUser?.id;
                      return (
                        <TR key={user.id}>
                          <TD>
                            <div className="font-medium">{user.username}</div>
                            <div className="text-xs text-muted-foreground">{user.email}</div>
                          </TD>
                          <TD>{user.role}</TD>
                          <TD>{user.enabled ? "Enabled" : "Locked"}</TD>
                          <TD>{formatDate(user.createdAt)}</TD>
                          <TD>
                            <div className="flex flex-wrap gap-2">
                              <Button variant="outline" className="h-8 px-2" onClick={() => startEdit(user)}>
                                <Edit2 className="h-4 w-4" />
                                Edit
                              </Button>
                              <Button
                                variant="outline"
                                className="h-8 px-2"
                                disabled={isSelf}
                                onClick={() => setRole(user, user.role === "ADMIN" ? "USER" : "ADMIN")}
                              >
                                {user.role === "ADMIN" ? <UserIcon className="h-4 w-4" /> : <Shield className="h-4 w-4" />}
                                {user.role === "ADMIN" ? "Make user" : "Make admin"}
                              </Button>
                              <Button
                                variant="outline"
                                className="h-8 px-2"
                                disabled={isSelf}
                                onClick={() => setEnabled(user, !user.enabled)}
                              >
                                {user.enabled ? <Lock className="h-4 w-4" /> : <Unlock className="h-4 w-4" />}
                                {user.enabled ? "Lock" : "Unlock"}
                              </Button>
                              <Button variant="destructive" className="h-8 px-2" disabled={isSelf} onClick={() => deleteUser(user)}>
                                <Trash2 className="h-4 w-4" />
                                Delete
                              </Button>
                            </div>
                          </TD>
                        </TR>
                      );
                    })}
                  </TBody>
                </Table>
              </CardContent>
            </Card>
          </div>
        </div>
      </AppShell>
    </Protected>
  );
}
