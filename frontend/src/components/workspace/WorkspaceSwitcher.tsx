import { useEffect, useState } from "react";
import { apiRequest } from "@/lib/api";
import { useAuth } from "@/contexts/AuthContext";

interface WorkspaceItem {
  id: string;
  name: string;
  slug: string;
}

export function WorkspaceSwitcher() {
  const { user } = useAuth();
  const [workspaces, setWorkspaces] = useState<WorkspaceItem[]>([]);
  const [activeId, setActiveId] = useState<string>(() => localStorage.getItem("qc_workspace_id") || "");

  useEffect(() => {
    if (!user) return;
    apiRequest<WorkspaceItem[]>("/workspaces")
      .then((list) => {
        setWorkspaces(list);
        if (!activeId && list.length > 0) {
          localStorage.setItem("qc_workspace_id", list[0].id);
          setActiveId(list[0].id);
        }
      })
      .catch(() => {});
  }, [user, activeId]);

  if (!user || workspaces.length === 0) return null;

  return (
    <select
      aria-label="Active workspace"
      value={activeId}
      onChange={(e) => {
        localStorage.setItem("qc_workspace_id", e.target.value);
        setActiveId(e.target.value);
        window.location.reload();
      }}
      className="h-8 rounded-lg border border-slate-300 bg-white px-2 text-xs font-medium dark:border-slate-700 dark:bg-slate-950"
    >
      {workspaces.map((ws) => (
        <option key={ws.id} value={ws.id}>
          {ws.name}
        </option>
      ))}
    </select>
  );
}
