"use client";

import Link from "next/link";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";

export default function RegisterPage() {
  return (
    <div className="flex min-h-screen items-center justify-center bg-background p-4">
      <Card className="w-full max-w-md">
        <CardHeader>
          <CardTitle>Không hỗ trợ tự đăng ký</CardTitle>
          <p className="text-sm text-muted-foreground">Tài khoản mới chỉ được tạo bởi admin hệ thống.</p>
        </CardHeader>
        <CardContent>
          <Button asChild className="w-full">
            <Link href="/login">Quay lại đăng nhập</Link>
          </Button>
        </CardContent>
      </Card>
    </div>
  );
}
