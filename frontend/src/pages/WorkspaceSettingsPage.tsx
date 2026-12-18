import React, { useEffect, useState } from "react";
import { apiRequest } from "@/lib/api";
import { useToast } from "@/components/ui/toast";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";

interface WorkspaceInfo {
  id: string;
  name: string;
  default_ai_provider: string;
  max_query_rows: number;
  require_query_approval: boolean;
}

interface DepartmentItem {
  id: string;
  name: string;
  description?: string;
}

interface MemberItem {
  id: string;
  email?: string;
  full_name?: string;
  role: string;
}

export function WorkspaceSettingsPage() {
  const { notify } = useToast();
  const [orgName, setOrgName] = useState("");
  const [wsName, setWsName] = useState("");
  const [currentWs, setCurrentWs] = useState<WorkspaceInfo | null>(null);
  const [departments, setDepartments] = useState<DepartmentItem[]>([]);
  const [members, setMembers] = useState<MemberItem[]>([]);
  const [deptName, setDeptName] = useState("");
  const [inviteEmail, setInviteEmail] = useState("");
  const [inviteRole, setInviteRole] = useState("analyst");

  const loadWorkspaceData = async () => {
    try {
      const ws = await apiRequest<WorkspaceInfo>("/workspaces/current");
      setCurrentWs(ws);
      setWsName(ws.name);
      const [depts, mems] = await Promise.all([
        apiRequest<DepartmentItem[]>("/workspaces/departments"),
        apiRequest<MemberItem[]>("/workspaces/members"),
      ]);
      setDepartments(depts);
      setMembers(mems);
    } catch {
      // No active workspace yet
    }
  };

  useEffect(() => {
    loadWorkspaceData();
  }, []);

  const handleBootstrapWorkspace = async (e: React.FormEvent) => {
    e.preventDefault();
    const org = await apiRequest<{ id: string }>("/workspaces/organizations", {
      method: "POST",
      body: JSON.stringify({ name: orgName || "Enterprise Org" }),
    });
    const ws = await apiRequest<{ id: string }>("/workspaces", {
      method: "POST",
      body: JSON.stringify({ organization_id: org.id, name: wsName || "Analytics Workspace" }),
    });
    localStorage.setItem("qc_workspace_id", ws.id);
    notify({ title: "Workspace created", variant: "success" });
    await loadWorkspaceData();
  };

  const handleAddDepartment = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiRequest("/workspaces/departments", { method: "POST", body: JSON.stringify({ name: deptName }) });
    setDeptName("");
    notify({ title: "Department added", variant: "success" });
    await loadWorkspaceData();
  };

  const handleInvite = async (e: React.FormEvent) => {
    e.preventDefault();
    const res = await apiRequest<{ token: string }>("/workspaces/invitations", {
      method: "POST",
      body: JSON.stringify({ email: inviteEmail, role: inviteRole }),
    });
    setInviteEmail("");
    notify({ title: "Invitation created", description: `Token: ${res.token.slice(0, 12)}...`, variant: "success" });
  };

  return (
    <div className="space-y-6 max-w-4xl">
      {!currentWs ? (
        <Card>
          <CardHeader><CardTitle>Create Organization & Workspace</CardTitle></CardHeader>
          <CardContent>
            <form onSubmit={handleBootstrapWorkspace} className="space-y-4">
              <Input placeholder="Organization Name" value={orgName} onChange={(e) => setOrgName(e.target.value)} required />
              <Input placeholder="Workspace Name" value={wsName} onChange={(e) => setWsName(e.target.value)} required />
              <Button type="submit">Create Workspace</Button>
            </form>
          </CardContent>
        </Card>
      ) : (
        <>
          <Card>
            <CardHeader><CardTitle>Workspace: {currentWs.name}</CardTitle></CardHeader>
            <CardContent className="flex flex-wrap gap-3 text-sm">
              <Badge variant="info">AI Provider: {currentWs.default_ai_provider}</Badge>
              <Badge>Max Rows: {currentWs.max_query_rows}</Badge>
              <Badge variant={currentWs.require_query_approval ? "warning" : "success"}>
                {currentWs.require_query_approval ? "Approval Required" : "Auto-Execute Safe SQL"}
              </Badge>
            </CardContent>
          </Card>

          <div className="grid gap-6 md:grid-cols-2">
            <Card>
              <CardHeader><CardTitle>Departments</CardTitle></CardHeader>
              <CardContent className="space-y-3">
                <form onSubmit={handleAddDepartment} className="flex gap-2">
                  <Input placeholder="e.g. Finance, RevOps" value={deptName} onChange={(e) => setDeptName(e.target.value)} required />
                  <Button type="submit" size="sm">Add</Button>
                </form>
                <ul className="space-y-1.5 text-sm">
                  {departments.map((d) => (
                    <li key={d.id} className="rounded-md border px-3 py-1.5 dark:border-slate-800">{d.name}</li>
                  ))}
                </ul>
              </CardContent>
            </Card>

            <Card>
              <CardHeader><CardTitle>Team Members & Invitations</CardTitle></CardHeader>
              <CardContent className="space-y-3">
                <form onSubmit={handleInvite} className="flex gap-2">
                  <Input type="email" placeholder="teammate@company.com" value={inviteEmail} onChange={(e) => setInviteEmail(e.target.value)} required />
                  <select
                    aria-label="Invite role"
                    value={inviteRole}
                    onChange={(e) => setInviteRole(e.target.value)}
                    className="rounded-lg border border-slate-300 px-2 text-xs dark:border-slate-700 dark:bg-slate-950"
                  >
                    <option value="analyst">analyst</option>
                    <option value="manager">manager</option>
                    <option value="viewer">viewer</option>
                  </select>
                  <Button type="submit" size="sm">Invite</Button>
                </form>
                <ul className="space-y-1.5 text-sm">
                  {members.map((m) => (
                    <li key={m.id} className="flex items-center justify-between rounded-md border px-3 py-1.5 dark:border-slate-800">
                      <span>{m.full_name || m.email}</span>
                      <Badge>{m.role}</Badge>
                    </li>
                  ))}
                </ul>
              </CardContent>
            </Card>
          </div>
        </>
      )}
    </div>
  );
}
