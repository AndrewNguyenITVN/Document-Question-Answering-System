"use client";

import { FormEvent, useEffect, useMemo, useState } from "react";
import { Lock, Pencil, Save, ShieldCheck, Trash2, Unlock, UserPlus, X } from "lucide-react";
import { AppShell } from "@/components/app-shell";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Table, TBody, TD, TH, THead, TR } from "@/components/ui/table";
import { endpoints } from "@/lib/api";
import { Protected, useAuth } from "@/lib/auth";
import { cn, formatDate } from "@/lib/utils";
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

function errorMessage(error: unknown) {
  if (typeof error === "object" && error && "response" in error) {
    const response = (error as { response?: { data?: { message?: string } } }).response;
    if (response?.data?.message) return response.data.message;
  }
  return "Không thể thực hiện thao tác. Vui lòng thử lại.";
}

export default function AdminUsersPage() {
  const { loading: authLoading, user: currentUser } = useAuth();
  const [users, setUsers] = useState<User[]>([]);
  const [form, setForm] = useState<UserForm>(emptyForm);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  const editingUser = useMemo(() => users.find((item) => item.id === editingId), [editingId, users]);

  async function load() {
    setLoading(true);
    setError("");
    try {
      const res = await endpoints.adminUsers();
      setUsers(res.data);
    } catch (err) {
      setError(errorMessage(err));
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

  function resetForm() {
    setEditingId(null);
    setForm(emptyForm);
    setMessage("");
    setError("");
  }

  function startEdit(target: User) {
    setEditingId(target.id);
    setForm({
      username: target.username,
      email: target.email,
      password: "",
      role: target.role,
      enabled: target.enabled
    });
    setMessage("");
    setError("");
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaving(true);
    setError("");
    setMessage("");

    try {
      if (editingId) {
        const payload: UpdateUserPayload = {
          username: form.username,
          email: form.email,
          role: form.role,
          enabled: form.enabled
        };
        if (form.password.trim()) payload.password = form.password;
        await endpoints.updateUser(editingId, payload);
        setMessage("Đã cập nhật tài khoản.");
      } else {
        const payload: CreateUserPayload = {
          username: form.username,
          email: form.email,
          password: form.password,
          role: form.role,
          enabled: form.enabled
        };
        await endpoints.createUser(payload);
        setMessage("Đã tạo tài khoản mới.");
      }
      await load();
      setForm(emptyForm);
      setEditingId(null);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setSaving(false);
    }
  }

  async function updateRole(target: User, role: Role) {
    setError("");
    setMessage("");
    try {
      await endpoints.updateUser(target.id, { role });
      await load();
      setMessage("Đã cập nhật quyền tài khoản.");
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  async function toggleEnabled(target: User) {
    setError("");
    setMessage("");
    try {
      if (target.enabled) {
        await endpoints.lockUser(target.id);
        setMessage("Đã khóa tài khoản.");
      } else {
        await endpoints.unlockUser(target.id);
        setMessage("Đã mở khóa tài khoản.");
      }
      await load();
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  async function deleteUser(target: User) {
    if (!window.confirm(`Xóa tài khoản ${target.username}?`)) return;
    setError("");
    setMessage("");
    try {
      await endpoints.deleteUser(target.id);
      if (editingId === target.id) resetForm();
      await load();
      setMessage("Đã xóa tài khoản.");
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  return (
    <Protected adminOnly>
      <AppShell adminOnly>
        <div className="mb-5 flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <h1 className="text-2xl font-semibold">Quản lý tài khoản</h1>
            <p className="text-sm text-muted-foreground">Admin tạo, sửa, khóa, xóa và phân quyền người dùng.</p>
          </div>
          <Button variant="outline" onClick={resetForm}>
            <UserPlus className="h-4 w-4" />
            Tạo mới
          </Button>
        </div>

        <div className="grid gap-5">
          <Card>
            <CardHeader>
              <CardTitle>{editingUser ? `Sửa ${editingUser.username}` : "Tạo tài khoản user"}</CardTitle>
            </CardHeader>
            <CardContent>
              <form className="grid gap-4 lg:grid-cols-6" onSubmit={submit}>
                <Input
                  className="lg:col-span-2"
                  minLength={3}
                  placeholder="Username"
                  required
                  value={form.username}
                  onChange={(event) => setForm((value) => ({ ...value, username: event.target.value }))}
                />
                <Input
                  className="lg:col-span-2"
                  placeholder="Email"
                  required
                  type="email"
                  value={form.email}
                  onChange={(event) => setForm((value) => ({ ...value, email: event.target.value }))}
                />
                <Input
                  className="lg:col-span-2"
                  minLength={6}
                  placeholder={editingId ? "Password mới (bỏ trống nếu giữ nguyên)" : "Password"}
                  required={!editingId}
                  type="password"
                  value={form.password}
                  onChange={(event) => setForm((value) => ({ ...value, password: event.target.value }))}
                />
                <select
                  className="h-10 rounded-md border bg-card px-3 text-sm outline-none focus:ring-2 focus:ring-ring lg:col-span-2"
                  value={form.role}
                  onChange={(event) => setForm((value) => ({ ...value, role: event.target.value as Role }))}
                >
                  <option value="USER">USER</option>
                  <option value="ADMIN">ADMIN</option>
                </select>
                <label className="flex h-10 items-center gap-2 rounded-md border bg-card px-3 text-sm lg:col-span-2">
                  <input
                    checked={form.enabled}
                    type="checkbox"
                    onChange={(event) => setForm((value) => ({ ...value, enabled: event.target.checked }))}
                  />
                  Đang hoạt động
                </label>
                <div className="flex gap-2 lg:col-span-2">
                  <Button className="flex-1" disabled={saving}>
                    <Save className="h-4 w-4" />
                    {editingId ? "Lưu" : "Tạo"}
                  </Button>
                  {editingId && (
                    <Button type="button" variant="outline" onClick={resetForm}>
                      <X className="h-4 w-4" />
                      Hủy
                    </Button>
                  )}
                </div>
              </form>
              {(error || message) && (
                <div
                  className={cn(
                    "mt-4 rounded-md border p-3 text-sm",
                    error ? "border-red-200 bg-red-50 text-red-700" : "border-emerald-200 bg-emerald-50 text-emerald-700"
                  )}
                >
                  {error || message}
                </div>
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Danh sách người dùng</CardTitle>
            </CardHeader>
            <CardContent className="overflow-x-auto">
              <Table>
                <THead>
                  <TR>
                    <TH>User</TH>
                    <TH>Role</TH>
                    <TH>Trạng thái</TH>
                    <TH>Ngày tạo</TH>
                    <TH>Thao tác</TH>
                  </TR>
                </THead>
                <TBody>
                  {loading && (
                    <TR>
                      <TD colSpan={5} className="text-center text-muted-foreground">Đang tải...</TD>
                    </TR>
                  )}
                  {!loading && users.length === 0 && (
                    <TR>
                      <TD colSpan={5} className="text-center text-muted-foreground">Chưa có người dùng.</TD>
                    </TR>
                  )}
                  {users.map((item) => {
                    const isCurrentUser = currentUser?.id === item.id;
                    return (
                      <TR key={item.id}>
                        <TD>
                          <div className="font-medium">{item.username}</div>
                          <div className="text-xs text-muted-foreground">{item.email}</div>
                        </TD>
                        <TD>{item.role}</TD>
                        <TD>{item.enabled ? "Hoạt động" : "Đã khóa"}</TD>
                        <TD>{formatDate(item.createdAt)}</TD>
                        <TD>
                          <div className="flex flex-wrap gap-2">
                            <Button className="h-8 px-2" title="Sửa" type="button" variant="outline" onClick={() => startEdit(item)}>
                              <Pencil className="h-4 w-4" />
                              Sửa
                            </Button>
                            <Button
                              className="h-8 px-2"
                              disabled={isCurrentUser}
                              title={item.enabled ? "Khóa" : "Mở khóa"}
                              type="button"
                              variant="outline"
                              onClick={() => toggleEnabled(item)}
                            >
                              {item.enabled ? <Lock className="h-4 w-4" /> : <Unlock className="h-4 w-4" />}
                              {item.enabled ? "Khóa" : "Mở"}
                            </Button>
                            <Button
                              className="h-8 px-2"
                              disabled={isCurrentUser}
                              title="Phân quyền"
                              type="button"
                              variant="outline"
                              onClick={() => updateRole(item, item.role === "ADMIN" ? "USER" : "ADMIN")}
                            >
                              <ShieldCheck className="h-4 w-4" />
                              {item.role === "ADMIN" ? "User" : "Admin"}
                            </Button>
                            <Button
                              className="h-8 px-2"
                              disabled={isCurrentUser}
                              title="Xóa"
                              type="button"
                              variant="destructive"
                              onClick={() => deleteUser(item)}
                            >
                              <Trash2 className="h-4 w-4" />
                              Xóa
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
      </AppShell>
    </Protected>
  );
}
