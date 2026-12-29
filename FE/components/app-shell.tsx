"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { usePathname } from "next/navigation";
import {
  BarChart3,
  Bot,
  FileText,
  Languages,
  LayoutDashboard,
  LogOut,
  MessageSquareWarning,
  PanelLeftClose,
  PanelLeftOpen,
  Settings,
  Shield,
  Upload,
  Users
} from "lucide-react";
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

/**
 * Pages that need the full width (chat) start with the navigation collapsed to icons; each kind of page remembers
 * the reader's own choice separately. Immersive pages (document comparison) also drop the top bar and most padding,
 * leaving the screen to the content; they provide their own way back.
 */
export function AppShell({
  children,
  adminOnly = false,
  navCollapsedByDefault = false,
  immersive = false
}: {
  children: React.ReactNode;
  adminOnly?: boolean;
  navCollapsedByDefault?: boolean;
  immersive?: boolean;
}) {
  const pathname = usePathname();
  const { user, logout } = useAuth();
  const storageKey = navCollapsedByDefault ? "dqas.nav.collapsed.focus" : "dqas.nav.collapsed";
  const [collapsed, setCollapsed] = useState(navCollapsedByDefault);
  const nav = user?.role === "ADMIN" ? [...mainNav, ...adminNav] : mainNav;
  const activeHref = nav
    .filter((item) => pathname === item.href || pathname.startsWith(`${item.href}/`))
    .sort((a, b) => b.href.length - a.href.length)[0]?.href;

  useEffect(() => {
    try {
      const stored = window.localStorage.getItem(storageKey);
      setCollapsed(stored === null ? navCollapsedByDefault : stored === "1");
    } catch {
      // Storage can be unavailable (private mode); the default layout still works.
      setCollapsed(navCollapsedByDefault);
    }
  }, [storageKey, navCollapsedByDefault]);

  function toggleCollapsed() {
    setCollapsed((value) => {
      try {
        window.localStorage.setItem(storageKey, value ? "0" : "1");
      } catch {
        // Ignore: the choice simply is not remembered.
      }
      return !value;
    });
  }

  return (
    <div className="flex min-h-screen bg-background">
      <aside className={cn("sticky top-0 hidden h-screen shrink-0 flex-col border-r bg-card transition-[width] duration-200 lg:flex", collapsed ? "w-16" : "w-72")}>
        <div className={cn("flex items-center border-b", collapsed ? "h-16 justify-center" : "justify-between p-5")}>
          {!collapsed && (
            <div className="min-w-0">
              <div className="text-lg font-semibold">DQAS</div>
              <div className="mt-1 text-xs text-muted-foreground">Internal Document QA</div>
            </div>
          )}
          <Button
            variant="ghost"
            className="h-9 w-9 shrink-0 p-0"
            onClick={toggleCollapsed}
            title={collapsed ? "Expand navigation" : "Collapse navigation"}
            aria-label={collapsed ? "Expand navigation" : "Collapse navigation"}
          >
            {collapsed ? <PanelLeftOpen className="h-4 w-4" /> : <PanelLeftClose className="h-4 w-4" />}
          </Button>
        </div>
        <nav className={cn("min-h-0 flex-1 space-y-1 overflow-y-auto scrollbar-thin", collapsed ? "p-2" : "p-3")}>
          {nav.map((item) => {
            const Icon = item.icon;
            const active = item.href === activeHref;
            return (
              <Link
                key={item.href}
                href={item.href}
                title={collapsed ? item.label : undefined}
                aria-label={item.label}
                className={cn(
                  "flex h-10 items-center gap-3 rounded-md text-sm hover:bg-muted",
                  collapsed ? "justify-center px-0" : "px-3",
                  active && "bg-primary text-primary-foreground hover:bg-primary"
                )}
              >
                <Icon className="h-4 w-4 shrink-0" />
                {!collapsed && <span className="truncate">{item.label}</span>}
              </Link>
            );
          })}
        </nav>
      </aside>
      <main className="min-w-0 flex-1">
        {!immersive && (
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
        )}
        <div className={immersive ? "p-2" : "p-5"}>{children}</div>
      </main>
    </div>
  );
}
