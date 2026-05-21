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
  usernameOrEmail: z.string().min(1),
  password: z.string().min(1)
});

type FormValues = z.infer<typeof schema>;

export default function LoginPage() {
  const { login } = useAuth();
  const [error, setError] = useState("");
  const form = useForm<FormValues>({ resolver: zodResolver(schema), defaultValues: { usernameOrEmail: "", password: "" } });

  async function onSubmit(values: FormValues) {
    setError("");
    try {
      const res = await endpoints.login(values);
      login(res.data);
    } catch {
      setError("Sai username/email hoặc password.");
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-background p-4">
      <Card className="w-full max-w-md">
        <CardHeader>
          <CardTitle>Đăng nhập DQAS</CardTitle>
          <p className="text-sm text-muted-foreground">Truy cập hệ thống hỏi đáp tài liệu nội bộ</p>
        </CardHeader>
        <CardContent>
          <form className="space-y-4" onSubmit={form.handleSubmit(onSubmit)}>
            <Input placeholder="Username hoặc email" {...form.register("usernameOrEmail")} />
            <Input placeholder="Password" type="password" {...form.register("password")} />
            {error && <div className="rounded-md border border-red-200 bg-red-50 p-3 text-sm text-red-700">{error}</div>}
            <Button className="w-full" disabled={form.formState.isSubmitting}>Login</Button>
          </form>
          <div className="mt-4 text-sm text-muted-foreground">
            Chưa có tài khoản? <Link className="font-medium text-primary" href="/register">Register</Link>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
