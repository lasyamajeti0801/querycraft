import React, { useEffect, useRef, useState } from "react";
import { GripVertical, Maximize2, Plus, Share2 } from "lucide-react";
import { apiRequest } from "@/lib/api";
import { useToast } from "@/components/ui/toast";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { ChartRenderer, ChartType } from "@/components/charts/ChartRenderer";
import { DashboardToolbar } from "@/components/dashboard/DashboardToolbar";

interface WidgetItem {
  id: string;
  title: string;
  chart_type: ChartType;
  sql_text: string;
  grid_w: number;
  grid_h: number;
}

interface DashboardItem {
  id: string;
  name: string;
  description?: string;
  auto_refresh_seconds: number;
  is_shared: boolean;
  widgets: WidgetItem[];
}

const DEMO_SERIES = [
  { category: "Q1", revenue: 42000 },
  { category: "Q2", revenue: 51500 },
  { category: "Q3", revenue: 49200 },
  { category: "Q4", revenue: 64800 },
];

export function DashboardsPage() {
  const { notify } = useToast();
  const containerRef = useRef<HTMLDivElement>(null);
  const [dashboards, setDashboards] = useState<DashboardItem[]>([]);
  const [activeId, setActiveId] = useState<string | null>(null);
  const [newName, setNewName] = useState("");
  const [widgetTitle, setWidgetTitle] = useState("");
  const [widgetType, setWidgetType] = useState<ChartType>("bar");
  const [widgetSql, setWidgetSql] = useState("SELECT region, SUM(revenue) AS total FROM sales GROUP BY region;");
  const [draggedId, setDraggedId] = useState<string | null>(null);
  const [dateFrom, setDateFrom] = useState("2026-01-01");
  const [dateTo, setDateTo] = useState("2026-12-31");
  const [segmentFilter, setSegmentFilter] = useState("");
  const [refreshSeconds, setRefreshSeconds] = useState(0);

  const loadDashboards = async () => {
    try {
      const list = await apiRequest<DashboardItem[]>("/dashboards");
      setDashboards(list);
      if (!activeId && list.length > 0) setActiveId(list[0].id);
    } catch {
      // ignore if workspace not selected
    }
  };

  useEffect(() => {
    loadDashboards();
  }, []);

  useEffect(() => {
    if (!refreshSeconds) return;
    const timer = setInterval(() => {
      loadDashboards();
    }, refreshSeconds * 1000);
    return () => clearInterval(timer);
  }, [refreshSeconds]);

  const activeDash = dashboards.find((d) => d.id === activeId) || dashboards[0] || null;

  const handleCreateDashboard = async (e: React.FormEvent) => {
    e.preventDefault();
    const created = await apiRequest<DashboardItem>("/dashboards", {
      method: "POST",
      body: JSON.stringify({ name: newName }),
    });
    setNewName("");
    setActiveId(created.id);
    notify({ title: "Dashboard created", variant: "success" });
    await loadDashboards();
  };

  const handleAddWidget = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeDash) return;
    await apiRequest(`/dashboards/${activeDash.id}/widgets`, {
      method: "POST",
      body: JSON.stringify({ title: widgetTitle, chart_type: widgetType, sql_text: widgetSql, grid_w: 6, grid_h: 4 }),
    });
    setWidgetTitle("");
    notify({ title: "Widget added", variant: "success" });
    await loadDashboards();
  };

  const handleToggleWidth = async (w: WidgetItem) => {
    if (!activeDash) return;
    const nextW = w.grid_w >= 12 ? 6 : 12;
    await apiRequest(`/dashboards/${activeDash.id}/widgets/${w.id}`, {
      method: "PATCH",
      body: JSON.stringify({ grid_w: nextW }),
    });
    await loadDashboards();
  };

  const handleDropWidget = (targetId: string) => {
    if (!draggedId || !activeDash || draggedId === targetId) return;
    const list = [...activeDash.widgets];
    const fromIdx = list.findIndex((w) => w.id === draggedId);
    const toIdx = list.findIndex((w) => w.id === targetId);
    if (fromIdx < 0 || toIdx < 0) return;
    const [moved] = list.splice(fromIdx, 1);
    list.splice(toIdx, 0, moved);
    setDashboards((prev) => prev.map((d) => (d.id === activeDash.id ? { ...d, widgets: list } : d)));
    setDraggedId(null);
  };

  const handleToggleFullscreen = () => {
    if (!document.fullscreenElement && containerRef.current?.requestFullscreen) {
      containerRef.current.requestFullscreen().catch(() => {});
    } else if (document.fullscreenElement && document.exitFullscreen) {
      document.exitFullscreen().catch(() => {});
    }
  };

  const filteredSeries = segmentFilter
    ? DEMO_SERIES.filter((r) => r.category.toLowerCase().includes(segmentFilter.toLowerCase()))
    : DEMO_SERIES;

  return (
    <div ref={containerRef} className="space-y-6">
      <Card>
        <CardHeader><CardTitle>Dashboards & Builder</CardTitle></CardHeader>
        <CardContent className="flex flex-wrap items-center gap-3">
          <form onSubmit={handleCreateDashboard} className="flex gap-2">
            <Input placeholder="New dashboard name" value={newName} onChange={(e) => setNewName(e.target.value)} required />
            <Button type="submit"><Plus className="h-4 w-4" /> Create</Button>
          </form>
          <div className="flex flex-wrap gap-2">
            {dashboards.map((d) => (
              <Button key={d.id} size="sm" variant={activeDash?.id === d.id ? "primary" : "outline"} onClick={() => setActiveId(d.id)}>
                {d.name}
              </Button>
            ))}
          </div>
        </CardContent>
      </Card>

      <DashboardToolbar
        dateFrom={dateFrom}
        dateTo={dateTo}
        segmentFilter={segmentFilter}
        refreshSeconds={refreshSeconds}
        onDateFromChange={setDateFrom}
        onDateToChange={setDateTo}
        onSegmentChange={setSegmentFilter}
        onRefreshSecondsChange={setRefreshSeconds}
        onManualRefresh={loadDashboards}
        onToggleFullscreen={handleToggleFullscreen}
      />

      {activeDash && (
        <>
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <CardTitle className="text-sm">{activeDash.name} — Add Widget</CardTitle>
                {activeDash.is_shared && <Badge variant="info"><Share2 className="h-3 w-3 mr-1" />Shared</Badge>}
              </div>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleAddWidget} className="grid gap-3 md:grid-cols-4">
                <Input placeholder="Widget title" value={widgetTitle} onChange={(e) => setWidgetTitle(e.target.value)} required />
                <select
                  aria-label="Widget chart type"
                  value={widgetType}
                  onChange={(e) => setWidgetType(e.target.value as ChartType)}
                  className="h-9 rounded-lg border border-slate-300 px-2 text-xs dark:border-slate-700 dark:bg-slate-950"
                >
                  {["bar", "line", "area", "pie", "kpi", "trend"].map((t) => (
                    <option key={t} value={t}>{t.toUpperCase()}</option>
                  ))}
                </select>
                <Input placeholder="SQL query" value={widgetSql} onChange={(e) => setWidgetSql(e.target.value)} required />
                <Button type="submit">Add Widget</Button>
              </form>
            </CardContent>
          </Card>

          <div className="grid grid-cols-12 gap-4">
            {activeDash.widgets.map((w) => (
              <div
                key={w.id}
                draggable
                onDragStart={() => setDraggedId(w.id)}
                onDragOver={(e) => e.preventDefault()}
                onDrop={() => handleDropWidget(w.id)}
                className={w.grid_w >= 12 ? "col-span-12" : "col-span-12 lg:col-span-6"}
              >
                <Card>
                  <CardHeader className="flex flex-row items-center justify-between py-3">
                    <div className="flex items-center gap-2">
                      <GripVertical className="h-4 w-4 cursor-grab text-slate-400" />
                      <CardTitle className="text-sm">{w.title}</CardTitle>
                    </div>
                    <Button size="sm" variant="ghost" onClick={() => handleToggleWidth(w)} aria-label="Resize widget">
                      <Maximize2 className="h-3.5 w-3.5" />
                    </Button>
                  </CardHeader>
                  <CardContent>
                    <ChartRenderer chartType={w.chart_type} columns={["category", "revenue"]} rows={filteredSeries} />
                  </CardContent>
                </Card>
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
