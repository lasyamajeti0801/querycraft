import { useEffect, useState } from "react";
import { apiRequest } from "@/lib/api";
import { useToast } from "@/components/ui/toast";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

interface ApprovalItem {
  id: string;
  sql_text: string;
  status: string;
  created_at: string;
}

interface SecurityLogItem {
  id: string;
  event_type: string;
  severity: string;
  sql_text: string;
  reason: string;
  created_at: string;
}

export function SecurityPage() {
  const { notify } = useToast();
  const [approvals, setApprovals] = useState<ApprovalItem[]>([]);
  const [logs, setLogs] = useState<SecurityLogItem[]>([]);

  const loadData = async () => {
    try {
      const [apps, audit] = await Promise.all([
        apiRequest<ApprovalItem[]>("/security/approvals"),
        apiRequest<SecurityLogItem[]>("/security/audit-logs"),
      ]);
      setApprovals(apps);
      setLogs(audit);
    } catch {
      // ignore if viewer lacks audit log access
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleDecision = async (id: string, decision: "approved" | "rejected") => {
    await apiRequest(`/security/approvals/${id}/decide`, {
      method: "POST",
      body: JSON.stringify({ decision }),
    });
    notify({ title: `Query ${decision}`, variant: "success" });
    await loadData();
  };

  return (
    <div className="space-y-6">
      <Card>
        <CardHeader><CardTitle>Query Approval Queue</CardTitle></CardHeader>
        <CardContent className="space-y-3">
          {approvals.length === 0 ? (
            <p className="text-sm text-slate-500">No pending query approval requests.</p>
          ) : (
            approvals.map((a) => (
              <div key={a.id} className="rounded-lg border p-3 space-y-2 dark:border-slate-800">
                <div className="flex items-center justify-between">
                  <Badge variant={a.status === "approved" ? "success" : a.status === "rejected" ? "danger" : "warning"}>
                    {a.status}
                  </Badge>
                  {a.status === "pending" && (
                    <div className="flex gap-2">
                      <Button size="sm" onClick={() => handleDecision(a.id, "approved")}>Approve</Button>
                      <Button size="sm" variant="danger" onClick={() => handleDecision(a.id, "rejected")}>Reject</Button>
                    </div>
                  )}
                </div>
                <pre className="rounded bg-slate-950 p-2 font-mono text-xs text-slate-100 overflow-x-auto">{a.sql_text}</pre>
              </div>
            ))
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader><CardTitle>Security Audit Logs</CardTitle></CardHeader>
        <CardContent className="space-y-2">
          {logs.length === 0 ? (
            <p className="text-sm text-slate-500">No blocked SQL security events recorded.</p>
          ) : (
            logs.map((l) => (
              <div key={l.id} className="rounded-lg border p-3 text-xs space-y-1 dark:border-slate-800">
                <div className="flex items-center gap-2">
                  <Badge variant={l.severity === "high" ? "danger" : "warning"}>{l.severity}</Badge>
                  <span className="font-semibold">{l.event_type}</span>
                  <span className="text-slate-500">{l.reason}</span>
                </div>
                <pre className="rounded bg-slate-100 p-2 font-mono dark:bg-slate-950 overflow-x-auto">{l.sql_text}</pre>
              </div>
            ))
          )}
        </CardContent>
      </Card>
    </div>
  );
}
