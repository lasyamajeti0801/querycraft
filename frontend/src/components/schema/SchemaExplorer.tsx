import { useState } from "react";
import { ChevronDown, ChevronRight, Columns3, Table2 } from "lucide-react";

export interface SchemaTable {
  name: string;
  columns: { name: string; type: string; nullable?: boolean }[];
}

export function SchemaExplorer({
  tables,
  onSelectColumn,
}: {
  tables: SchemaTable[];
  onSelectColumn?: (table: string, column: string) => void;
}) {
  const [expanded, setExpanded] = useState<Record<string, boolean>>({});

  if (tables.length === 0) {
    return <p className="text-xs text-slate-500">No tables discovered yet.</p>;
  }

  return (
    <div className="space-y-1 text-sm">
      {tables.map((t) => {
        const isOpen = !!expanded[t.name];
        return (
          <div key={t.name} className="rounded-lg border border-slate-200 dark:border-slate-800">
            <button
              type="button"
              onClick={() => setExpanded((prev) => ({ ...prev, [t.name]: !prev[t.name] }))}
              className="flex w-full items-center gap-2 px-2.5 py-1.5 text-left font-medium hover:bg-slate-50 dark:hover:bg-slate-800"
            >
              {isOpen ? <ChevronDown className="h-3.5 w-3.5" /> : <ChevronRight className="h-3.5 w-3.5" />}
              <Table2 className="h-3.5 w-3.5 text-brand-600" />
              <span className="truncate">{t.name}</span>
              <span className="ml-auto text-xs text-slate-400">{t.columns.length}</span>
            </button>
            {isOpen && (
              <ul className="border-t border-slate-100 px-3 py-1.5 space-y-1 dark:border-slate-800">
                {t.columns.map((c) => (
                  <li key={c.name}>
                    <button
                      type="button"
                      onClick={() => onSelectColumn?.(t.name, c.name)}
                      className="flex w-full items-center justify-between text-xs text-slate-600 hover:text-brand-600 dark:text-slate-300"
                    >
                      <span className="flex items-center gap-1.5">
                        <Columns3 className="h-3 w-3 text-slate-400" />
                        {c.name}
                      </span>
                      <span className="font-mono text-[11px] text-slate-400">{c.type}</span>
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </div>
        );
      })}
    </div>
  );
}
