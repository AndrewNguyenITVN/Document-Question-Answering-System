"use client";

import Link from "next/link";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { endpoints } from "@/lib/api";
import { useAuth } from "@/lib/auth";

const schema = z.object({
  username: z.string().min(3),
  email: z.string().email(),
  password: z.string().min(6)
});

type FormValues = z.infer<typeof schema>;

export default function RegisterPage() {
  const { login } = useAuth();
  const [error, setError] = useState("");
  const form = useForm<FormValues>({ resolver: zodResolver(schema), defaultValues: { username: "", email: "", password: "" } });

  async function onSubmit(values: FormValues) {
    setError("");
    try {
      const res = await endpoints.register(values);
      login(res.data);
    } catch {
      setError("Không thể tạo tài khoản. Username hoặc email có thể đã tồn tại.");
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-background p-4">
      <Card className="w-full max-w-md">
        <CardHeader>
          <CardTitle>Tạo tài khoản</CardTitle>
          <p className="text-sm text-muted-foreground">Tài khoản mới mặc định có quyền USER</p>
        </CardHeader>
        <CardContent>
          <form className="space-y-4" onSubmit={form.handleSubmit(onSubmit)}>
            <Input placeholder="Username" {...form.register("username")} />
            <Input placeholder="Email" {...form.register("email")} />
            <Input placeholder="Password" type="password" {...form.register("password")} />
            {error && <div className="rounded-md border border-red-200 bg-red-50 p-3 text-sm text-red-700">{error}</div>}
            <Button className="w-full" disabled={form.formState.isSubmitting}>Register</Button>
          </form>
          <div className="mt-4 text-sm text-muted-foreground">
            Đã có tài khoản? <Link className="font-medium text-primary" href="/login">Login</Link>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
