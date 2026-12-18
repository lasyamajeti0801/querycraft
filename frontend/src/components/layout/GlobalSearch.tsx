import { useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Search } from "lucide-react";

const SEARCHABLE_ROUTES = [
  { label: "AI Conversational Assistant", path: "/assistant", keywords: "chat nl sql ask ai" },
  { label: "SQL Editor & Schema Explorer", path: "/sql-editor", keywords: "sql editor explain transpile" },
  { label: "Interactive Dashboards", path: "/dashboards", keywords: "charts kpi builder widgets" },
  { label: "Database Connections", path: "/datasources", keywords: "postgres mysql sqlite mssql" },
  { label: "CSV & Excel Datasets", path: "/datasets", keywords: "upload profile version" },
  { label: "Query History & Plans", path: "/history", keywords: "executions cache explain" },
  { label: "Reports & Scheduled Exports", path: "/reports", keywords: "pdf csv excel schedule" },
  { label: "SQL Security & Approvals", path: "/security", keywords: "audit approvals guard" },
  { label: "Workspace & Team Settings", path: "/workspaces", keywords: "tenant team invite roles" },
  { label: "Enterprise Admin & Telemetry", path: "/admin", keywords: "tokens health audit" },
];

export function GlobalSearch() {
  const [query, setQuery] = useState("");
  const [open, setOpen] = useState(false);
  const navigate = useNavigate();

  const matches = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return [];
    return SEARCHABLE_ROUTES.filter(
      (r) => r.label.toLowerCase().includes(q) || r.keywords.includes(q)
    );
  }, [query]);

  return (
    <div className="relative w-full max-w-md">
      <div className="relative flex items-center">
        <Search className="pointer-events-none absolute left-3 h-4 w-4 text-slate-400" />
        <input
          type="search"
          aria-label="Global workspace search"
          value={query}
          onFocus={() => setOpen(true)}
          onBlur={() => setTimeout(() => setOpen(false), 150)}
          onChange={(e) => {
            setQuery(e.target.value);
            setOpen(true);
          }}
          placeholder="Search workspaces, queries, dashboards, data sources..."
          className="h-9 w-full rounded-lg border border-slate-300 bg-slate-50 pl-9 pr-3 text-sm focus:border-brand-500 focus:bg-white focus:outline-none dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100"
        />
      </div>
      {open && matches.length > 0 && (
        <ul
          role="listbox"
          className="absolute z-40 mt-1 w-full rounded-lg border border-slate-200 bg-white py-1 shadow-lg dark:border-slate-700 dark:bg-slate-900"
        >
          {matches.map((m) => (
            <li key={m.path}>
              <button
                type="button"
                onMouseDown={() => {
                  navigate(m.path);
                  setQuery("");
                  setOpen(false);
                }}
                className="flex w-full items-center justify-between px-3 py-2 text-left text-sm hover:bg-slate-100 dark:hover:bg-slate-800"
              >
                <span>{m.label}</span>
                <span className="text-xs text-slate-400">{m.path}</span>
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
