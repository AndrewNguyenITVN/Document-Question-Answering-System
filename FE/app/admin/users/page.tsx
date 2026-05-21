"use client";

import { useEffect, useState } from "react";
import { AppShell } from "@/components/app-shell";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Table, TBody, TD, TH, THead, TR } from "@/components/ui/table";
import { endpoints } from "@/lib/api";
import { Protected } from "@/lib/auth";
import { formatDate } from "@/lib/utils";
import type { Role, User } from "@/types/api";

export default function AdminUsersPage() {
  const [users, setUsers] = useState<User[]>([]);
  const load = () => endpoints.adminUsers().then((res) => setUsers(res.data));
  useEffect(() => { load(); }, []);

  async function updateRole(user: User, role: Role) {
    await endpoints.updateUser(user.id, { role });
    load();
  }

  return (
    <Protected adminOnly>
      <AppShell adminOnly>
        <h1 className="mb-5 text-2xl font-semibold">User management</h1>
        <Card>
          <CardContent>
            <Table>
              <THead><TR><TH>User</TH><TH>Role</TH><TH>Status</TH><TH>Created</TH><TH>Actions</TH></TR></THead>
              <TBody>
                {users.map((user) => (
                  <TR key={user.id}>
                    <TD><div className="font-medium">{user.username}</div><div className="text-xs text-muted-foreground">{user.email}</div></TD>
                    <TD>{user.role}</TD>
                    <TD>{user.enabled ? "Enabled" : "Disabled"}</TD>
                    <TD>{formatDate(user.createdAt)}</TD>
                    <TD className="space-x-2">
                      <Button variant="outline" className="h-8 px-2" onClick={() => updateRole(user, user.role === "ADMIN" ? "USER" : "ADMIN")}>Toggle role</Button>
                      <Button variant="destructive" className="h-8 px-2" onClick={async () => { await endpoints.deleteUser(user.id); load(); }}>Delete</Button>
                    </TD>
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
