import { useEffect, useState } from "react";
import { useLocation } from "react-router-dom";
import { BarChart3, Play } from "lucide-react";
import { apiRequest } from "@/lib/api";
import { useToast } from "@/components/ui/toast";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { SchemaExplorer, SchemaTable } from "@/components/schema/SchemaExplorer";
import { ResultsTable } from "@/components/query/ResultsTable";
import { ChartRenderer, ChartType } from "@/components/charts/ChartRenderer";
import { InsightsPanel, InsightsPayload } from "@/components/analytics/InsightsPanel";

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
  const [columns, setColumns] = useState<string[]>([]);
  const [rows, setRows] = useState<Record<string, unknown>[]>([]);
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [execMeta, setExecMeta] = useState<{ ms: number; cacheHit: boolean } | null>(null);
  const [plan, setPlan] = useState<unknown[] | null>(null);
  const [chartType, setChartType] = useState<ChartType>("bar");
  const [insights, setInsights] = useState<InsightsPayload | null>(null);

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

  const handleExecute = async (targetPage = 1) => {
    if (!datasourceId) {
      notify({ title: "Select a data source first", variant: "error" });
      return;
    }
    try {
      const res = await apiRequest<{
        execution: { execution_ms: number; cache_hit: boolean };
        columns: string[];
        pagination: { items: Record<string, unknown>[]; page: number; total_pages: number };
      }>("/queries/execute", {
        method: "POST",
        body: JSON.stringify({ datasource_id: datasourceId, sql, page: targetPage, page_size: 25 }),
      });
      setColumns(res.columns);
      setRows(res.pagination.items);
      setPage(res.pagination.page);
      setTotalPages(res.pagination.total_pages);
      setExecMeta({ ms: res.execution.execution_ms, cacheHit: res.execution.cache_hit });

      const analysis = await apiRequest<{
        chart_recommendations: { chart_type: ChartType }[];
        insights: InsightsPayload;
      }>("/analytics/analyze", {
        method: "POST",
        body: JSON.stringify({ columns: res.columns, rows: res.pagination.items, question: nlPrompt }),
      });
      if (analysis.chart_recommendations.length > 0) {
        setChartType(analysis.chart_recommendations[0].chart_type);
      }
      setInsights(analysis.insights);
    } catch (err) {
      notify({ title: "Execution blocked or failed", description: err instanceof Error ? err.message : "Error", variant: "error" });
    }
  };

  const handlePlan = async () => {
    if (!datasourceId) return;
    const res = await apiRequest<{ plan: unknown[] }>("/queries/explain", {
      method: "POST",
      body: JSON.stringify({ datasource_id: datasourceId, sql }),
    });
    setPlan(res.plan);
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
          <SchemaExplorer tables={schema} onSelectColumn={(t, c) => setSql((prev) => `${prev}\n-- ${t}.${c}`)} />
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
              <Button size="sm" onClick={() => handleExecute(1)}>
                <Play className="h-3.5 w-3.5" /> Execute
              </Button>
              <Button size="sm" variant="secondary" onClick={handlePlan}>EXPLAIN Plan</Button>
              <Button size="sm" variant="secondary" onClick={handleExplain}>Explain NL</Button>
              {["sqlite", "postgresql", "mysql", "mssql"].map((d) => (
                <Button key={d} size="sm" variant={dialect === d ? "primary" : "outline"} onClick={() => handleTranspile(d)}>
                  {d}
                </Button>
              ))}
            </div>
            <textarea
              aria-label="SQL Editor"
              rows={7}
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

        {execMeta && (
          <>
            <Card>
              <CardHeader>
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <CardTitle className="text-sm flex items-center gap-2">
                    <BarChart3 className="h-4 w-4 text-brand-600" /> Interactive Visualization
                  </CardTitle>
                  <select
                    aria-label="Visualization type"
                    value={chartType}
                    onChange={(e) => setChartType(e.target.value as ChartType)}
                    className="h-8 rounded-lg border border-slate-300 px-2 text-xs dark:border-slate-700 dark:bg-slate-950"
                  >
                    {["bar", "line", "area", "pie", "scatter", "heatmap", "histogram", "kpi", "pivot", "trend", "comparative"].map((t) => (
                      <option key={t} value={t}>{t.toUpperCase()}</option>
                    ))}
                  </select>
                </div>
              </CardHeader>
              <CardContent>
                <ChartRenderer chartType={chartType} columns={columns} rows={rows} />
              </CardContent>
            </Card>

            {insights && <InsightsPanel insights={insights} />}

            <Card>
              <CardHeader>
                <div className="flex items-center justify-between">
                  <CardTitle className="text-sm">Query Results</CardTitle>
                  <div className="flex gap-2">
                    <Badge variant="info">{execMeta.ms} ms</Badge>
                    {execMeta.cacheHit && <Badge variant="success">Cached</Badge>}
                  </div>
                </div>
              </CardHeader>
              <CardContent>
                <ResultsTable columns={columns} rows={rows} page={page} totalPages={totalPages} onPageChange={(p) => handleExecute(p)} />
              </CardContent>
            </Card>
          </>
        )}

        {plan && (
          <Card>
            <CardHeader><CardTitle className="text-sm">Execution Plan</CardTitle></CardHeader>
            <CardContent>
              <pre className="rounded bg-slate-950 p-3 font-mono text-xs text-slate-100 overflow-x-auto">
                {JSON.stringify(plan, null, 2)}
              </pre>
            </CardContent>
          </Card>
        )}
      </div>
    </div>
  );
}
