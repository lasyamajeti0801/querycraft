import { useEffect, useState } from "react";
import { useLocation } from "react-router-dom";
import { apiRequest } from "@/lib/api";
import { useToast } from "@/components/ui/toast";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { SchemaExplorer, SchemaTable } from "@/components/schema/SchemaExplorer";

interface DataSourceItem {
  id: string;
  name: string;
  db_type: string;
}

export function SqlEditorPage() {
  const location = useLocation();
  const { notify } = useToast();
  const initialState = (location.state as { sql?: string; datasourceId?: string } | null) || {};
  const [sources, setSources] = useState<DataSourceItem[]>([]);
  const [datasourceId, setDatasourceId] = useState(initialState.datasourceId || "");
  const [dialect, setDialect] = useState("sqlite");
  const [nlPrompt, setNlPrompt] = useState("");
  const [sql, setSql] = useState(initialState.sql || "SELECT 1 AS status;");
  const [explanation, setExplanation] = useState<string>("");
  const [schema, setSchema] = useState<SchemaTable[]>([]);

  useEffect(() => {
    apiRequest<DataSourceItem[]>("/datasources")
      .then((list) => {
        setSources(list);
        if (!datasourceId && list.length > 0) {
          setDatasourceId(list[0].id);
          setDialect(list[0].db_type);
        }
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    if (!datasourceId) return;
    apiRequest<{ tables: SchemaTable[] }>(`/datasources/${datasourceId}/schema`)
      .then((res) => setSchema(res.tables))
      .catch(() => setSchema([]));
  }, [datasourceId]);

  const handleGenerate = async () => {
    if (!nlPrompt.trim()) return;
    const res = await apiRequest<{ sql: string; explanation: string }>("/sql/generate", {
      method: "POST",
      body: JSON.stringify({ question: nlPrompt, datasource_id: datasourceId || undefined, target_dialect: dialect }),
    });
    setSql(res.sql);
    setExplanation(res.explanation);
    notify({ title: "SQL generated", variant: "success" });
  };

  const handleTranspile = async (target: string) => {
    const res = await apiRequest<{ sql: string }>("/sql/transpile", {
      method: "POST",
      body: JSON.stringify({ sql, source_dialect: dialect, target_dialect: target }),
    });
    setSql(res.sql);
    setDialect(target);
    notify({ title: `Transpiled to ${target}` });
  };

  const handleExplain = async () => {
    const res = await apiRequest<{ summary: string }>("/sql/explain", {
      method: "POST",
      body: JSON.stringify({ sql, dialect }),
    });
    setExplanation(res.summary);
  };

  return (
    <div className="grid gap-6 lg:grid-cols-4">
      <Card className="lg:col-span-1">
        <CardHeader><CardTitle className="text-sm">Schema Explorer</CardTitle></CardHeader>
        <CardContent className="space-y-3">
          <select
            aria-label="SQL Editor data source"
            value={datasourceId}
            onChange={(e) => setDatasourceId(e.target.value)}
            className="h-9 w-full rounded-lg border border-slate-300 px-2 text-xs dark:border-slate-700 dark:bg-slate-950"
          >
            <option value="">Select data source</option>
            {sources.map((s) => (
              <option key={s.id} value={s.id}>{s.name} ({s.db_type})</option>
            ))}
          </select>
          <SchemaExplorer
            tables={schema}
            onSelectColumn={(t, c) => setSql((prev) => `${prev}\n-- ${t}.${c}`)}
          />
        </CardContent>
      </Card>

      <div className="lg:col-span-3 space-y-4">
        <Card>
          <CardHeader><CardTitle>Natural Language to SQL Studio</CardTitle></CardHeader>
          <CardContent className="space-y-3">
            <div className="flex gap-2">
              <Input
                placeholder="Describe the query (e.g. Top 5 regions by total revenue)"
                value={nlPrompt}
                onChange={(e) => setNlPrompt(e.target.value)}
              />
              <Button onClick={handleGenerate}>Generate SQL</Button>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-xs font-medium text-slate-500">Target Dialect:</span>
              {["sqlite", "postgresql", "mysql", "mssql"].map((d) => (
                <Button key={d} size="sm" variant={dialect === d ? "primary" : "outline"} onClick={() => handleTranspile(d)}>
                  {d}
                </Button>
              ))}
              <Button size="sm" variant="secondary" onClick={handleExplain}>Explain SQL</Button>
            </div>
            <textarea
              aria-label="SQL Editor"
              rows={10}
              value={sql}
              onChange={(e) => setSql(e.target.value)}
              className="w-full rounded-lg border border-slate-300 bg-slate-950 p-3 font-mono text-xs text-slate-100 focus:outline-none focus:ring-2 focus:ring-brand-500 dark:border-slate-700"
            />
            {explanation && (
              <div className="rounded-lg border border-indigo-200 bg-indigo-50 p-3 text-xs text-indigo-900 dark:border-indigo-900 dark:bg-indigo-950/40 dark:text-indigo-200">
                <strong>Explanation:</strong> {explanation}
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
