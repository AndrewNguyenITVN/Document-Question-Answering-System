"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { BarChart3, Bot, FileText, Languages, LayoutDashboard, LogOut, MessageSquareWarning, Settings, Shield, Upload, Users } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useAuth } from "@/lib/auth";
import { cn } from "@/lib/utils";

const mainNav = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/documents", label: "Documents", icon: FileText },
  { href: "/documents/upload", label: "Upload", icon: Upload },
  { href: "/translate", label: "Translate PDF", icon: Languages },
  { href: "/chat", label: "Chat", icon: Bot },
  { href: "/settings", label: "Settings", icon: Settings }
];

const adminNav = [
  { href: "/admin/dashboard", label: "Admin dashboard", icon: BarChart3 },
  { href: "/admin/users", label: "Users", icon: Users },
  { href: "/admin/documents", label: "All documents", icon: FileText },
 { href: "/admin/ai-logs", label: "AI logs", icon: Shield },
 { href: "/admin/feedback", label: "Feedback", icon: MessageSquareWarning },
 { href: "/admin/retrieval-eval", label: "RAG benchmark", icon: BarChart3 },
  { href: "/admin/settings", label: "Admin settings", icon: Settings }
];

export function AppShell({ children, adminOnly = false }: { children: React.ReactNode; adminOnly?: boolean }) {
  const pathname = usePathname();
  const { user, logout } = useAuth();
  const nav = user?.role === "ADMIN" ? [...mainNav, ...adminNav] : mainNav;
  const activeHref = nav
    .filter((item) => pathname === item.href || pathname.startsWith(`${item.href}/`))
    .sort((a, b) => b.href.length - a.href.length)[0]?.href;

  return (
    <div className="flex min-h-screen bg-background">
      <aside className="hidden w-72 border-r bg-card lg:block">
        <div className="border-b p-5">
          <div className="text-lg font-semibold">DQAS</div>
          <div className="mt-1 text-xs text-muted-foreground">Internal Document QA</div>
        </div>
        <nav className="space-y-1 p-3">
          {nav.map((item) => {
            const Icon = item.icon;
            const active = item.href === activeHref;
            return (
              <Link
                key={item.href}
                href={item.href}
                className={cn("flex h-10 items-center gap-3 rounded-md px-3 text-sm hover:bg-muted", active && "bg-primary text-primary-foreground hover:bg-primary")}
              >
                <Icon className="h-4 w-4" />
                <span className="truncate">{item.label}</span>
              </Link>
            );
          })}
        </nav>
      </aside>
      <main className="min-w-0 flex-1">
        <header className="flex h-16 items-center justify-between border-b bg-card px-5">
          <div>
            <div className="text-sm font-medium">{adminOnly ? "Administration" : "Workspace"}</div>
            <div className="text-xs text-muted-foreground">{user?.username} · {user?.role}</div>
          </div>
          <Button variant="outline" onClick={logout}>
            <LogOut className="h-4 w-4" />
            Logout
          </Button>
        </header>
        <div className="p-5">{children}</div>
      </main>
    </div>
  );
}
