import { useEffect, useState } from "react";
import { apiRequest } from "@/lib/api";
import { useToast } from "@/components/ui/toast";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { KpiCard } from "@/components/charts/KpiCard";

interface AdminUser {
  id: string;
  email: string;
  full_name: string;
  role: string;
  is_active: boolean;
}

interface AuditLog {
  id: string;
  action: string;
  resource_type: string;
  created_at: string;
}

interface HealthSummary {
  status: string;
  components: { metadata_db: string; cache: string };
  metrics: { total_queries_executed: number; security_events_logged: number; rate_limit_rpm: number };
}

export function AdminPage() {
  const { notify } = useToast();
  const [users, setUsers] = useState<AdminUser[]>([]);
  const [aiUsage, setAiUsage] = useState<{ total_requests: number; total_tokens: number }>({
    total_requests: 0,
    total_tokens: 0,
  });
  const [health, setHealth] = useState<HealthSummary | null>(null);
  const [auditLogs, setAuditLogs] = useState<AuditLog[]>([]);

  const loadAdmin = async () => {
    try {
      const [u, ai, h, logs] = await Promise.all([
        apiRequest<AdminUser[]>("/admin/users"),
        apiRequest<{ total_requests: number; total_tokens: number }>("/admin/ai-usage"),
        apiRequest<HealthSummary>("/monitoring/health"),
        apiRequest<AuditLog[]>("/admin/audit-logs"),
      ]);
      setUsers(u);
      setAiUsage(ai);
      setHealth(h);
      setAuditLogs(logs);
    } catch {
      // ignore if user is not global admin
    }
  };

  useEffect(() => {
    loadAdmin();
  }, []);

  const handleRoleChange = async (id: string, role: string) => {
    await apiRequest(`/admin/users/${id}`, {
      method: "PATCH",
      body: JSON.stringify({ role }),
    });
    notify({ title: "User role updated", variant: "success" });
    await loadAdmin();
  };

  return (
    <div className="space-y-6">
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <KpiCard label="Platform Status" value={health?.status?.toUpperCase() || "UNKNOWN"} subtitle={`DB: ${health?.components.metadata_db || "-"}`} />
        <KpiCard label="Queries Executed" value={health?.metrics.total_queries_executed ?? 0} subtitle={`Rate Limit: ${health?.metrics.rate_limit_rpm ?? 120} rpm`} />
        <KpiCard label="AI Requests" value={aiUsage.total_requests} subtitle={`${aiUsage.total_tokens} tokens consumed`} />
        <KpiCard label="Security Events" value={health?.metrics.security_events_logged ?? 0} subtitle="Blocked / flagged SQL" />
      </div>

      <Card>
        <CardHeader><CardTitle>User & Role Management</CardTitle></CardHeader>
        <CardContent className="space-y-2">
          {users.length === 0 ? (
            <p className="text-sm text-slate-500">Admin privileges required to manage enterprise users.</p>
          ) : (
            users.map((u) => (
              <div key={u.id} className="flex flex-wrap items-center justify-between gap-2 rounded-lg border p-3 text-xs dark:border-slate-800">
                <div>
                  <p className="font-medium text-sm">{u.full_name} ({u.email})</p>
                  <Badge variant={u.is_active ? "success" : "danger"}>{u.is_active ? "Active" : "Disabled"}</Badge>
                </div>
                <div className="flex gap-1.5">
                  {["admin", "manager", "analyst", "viewer"].map((r) => (
                    <Button key={r} size="sm" variant={u.role === r ? "primary" : "outline"} onClick={() => handleRoleChange(u.id, r)}>
                      {r}
                    </Button>
                  ))}
                </div>
              </div>
            ))
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader><CardTitle>Global Audit Logs</CardTitle></CardHeader>
        <CardContent className="space-y-1.5 text-xs">
          {auditLogs.slice(0, 20).map((l) => (
            <div key={l.id} className="flex items-center justify-between rounded border px-3 py-1.5 dark:border-slate-800">
              <span className="font-mono font-medium">{l.action}</span>
              <span className="text-slate-500">{l.resource_type}</span>
            </div>
          ))}
        </CardContent>
      </Card>
    </div>
  );
}
