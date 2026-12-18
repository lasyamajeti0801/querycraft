import React, { useEffect, useState } from "react";
import { Download, Mail } from "lucide-react";
import { apiRequest, getAuthHeaders } from "@/lib/api";
import { useToast } from "@/components/ui/toast";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";

interface ScheduleItem {
  id: string;
  name: string;
  export_format: string;
  cron_expression: string;
  recipients_csv: string;
}

interface HistoryItem {
  id: string;
  export_format: string;
  row_count: number;
  status: string;
  delivered_to?: string;
  created_at: string;
}

export function ReportsPage() {
  const { notify } = useToast();
  const [schedules, setSchedules] = useState<ScheduleItem[]>([]);
  const [history, setHistory] = useState<HistoryItem[]>([]);
  const [name, setName] = useState("");
  const [sqlText, setSqlText] = useState("SELECT region, SUM(revenue) AS total FROM sales GROUP BY region;");
  const [exportFormat, setExportFormat] = useState("pdf");
  const [recipients, setRecipients] = useState("exec@company.com");

  const loadData = async () => {
    try {
      const [s, h] = await Promise.all([
        apiRequest<ScheduleItem[]>("/reports/schedules"),
        apiRequest<HistoryItem[]>("/reports/history"),
      ]);
      setSchedules(s);
      setHistory(h);
    } catch {
      // ignore if workspace not set
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleInstantExport = async (fmt: "csv" | "json" | "excel" | "pdf") => {
    const res = await fetch("/api/v1/reports/export", {
      method: "POST",
      headers: getAuthHeaders(),
      body: JSON.stringify({
        title: "Executive Analytics Summary",
        export_format: fmt,
        columns: ["region", "revenue"],
        rows: [
          { region: "North America", revenue: 124500 },
          { region: "EMEA", revenue: 98200 },
          { region: "APAC", revenue: 74100 },
        ],
        summary: "Observed regional revenue distribution across Q4.",
      }),
    });
    if (!res.ok) {
      notify({ title: "Export denied or failed", variant: "error" });
      return;
    }
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `querycraft_report.${fmt === "excel" ? "xlsx" : fmt}`;
    a.click();
    URL.revokeObjectURL(url);
    notify({ title: `Exported ${fmt.toUpperCase()}`, variant: "success" });
    await loadData();
  };

  const handleChartSvgExport = () => {
    const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="400" height="160"><rect width="400" height="160" fill="#ffffff"/><text x="20" y="30" font-size="16" fill="#1e293b">QueryCraft Chart Export</text><rect x="30" y="60" width="90" height="60" fill="#4f46e5"/><rect x="150" y="45" width="90" height="75" fill="#0ea5e9"/><rect x="270" y="75" width="90" height="45" fill="#10b981"/></svg>`;
    const blob = new Blob([svg], { type: "image/svg+xml" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "querycraft_chart.svg";
    a.click();
    URL.revokeObjectURL(url);
    notify({ title: "Chart image exported", variant: "success" });
  };

  const handleCreateSchedule = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiRequest("/reports/schedules", {
      method: "POST",
      body: JSON.stringify({
        name,
        sql_text: sqlText,
        export_format: exportFormat,
        recipients: recipients.split(",").map((r) => r.trim()),
      }),
    });
    setName("");
    notify({ title: "Scheduled report created", variant: "success" });
    await loadData();
  };

  return (
    <div className="space-y-6">
      <Card>
        <CardHeader><CardTitle>Instant Exports & Chart Image Capture</CardTitle></CardHeader>
        <CardContent className="flex flex-wrap gap-2">
          {(["csv", "json", "excel", "pdf"] as const).map((fmt) => (
            <Button key={fmt} variant="outline" onClick={() => handleInstantExport(fmt)}>
              <Download className="h-4 w-4" /> Export {fmt.toUpperCase()}
            </Button>
          ))}
          <Button variant="secondary" onClick={handleChartSvgExport}>Export Chart Image</Button>
        </CardContent>
      </Card>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader><CardTitle>Schedule Recurring Report</CardTitle></CardHeader>
          <CardContent className="space-y-4">
            <form onSubmit={handleCreateSchedule} className="space-y-3">
              <Input placeholder="Report Name" value={name} onChange={(e) => setName(e.target.value)} required />
              <Input placeholder="SQL Query" value={sqlText} onChange={(e) => setSqlText(e.target.value)} required />
              <div className="flex gap-2">
                <select
                  aria-label="Scheduled format"
                  value={exportFormat}
                  onChange={(e) => setExportFormat(e.target.value)}
                  className="h-9 rounded-lg border border-slate-300 px-2 text-xs dark:border-slate-700 dark:bg-slate-950"
                >
                  <option value="pdf">PDF</option>
                  <option value="excel">Excel</option>
                  <option value="csv">CSV</option>
                  <option value="json">JSON</option>
                </select>
                <Input placeholder="Recipients (comma-separated)" value={recipients} onChange={(e) => setRecipients(e.target.value)} />
              </div>
              <Button type="submit"><Mail className="h-4 w-4" /> Create Schedule</Button>
            </form>
            <div className="space-y-2">
              {schedules.map((s) => (
                <div key={s.id} className="flex items-center justify-between rounded-lg border p-2.5 text-xs dark:border-slate-800">
                  <div>
                    <p className="font-medium">{s.name}</p>
                    <p className="text-slate-500">{s.cron_expression} · {s.recipients_csv}</p>
                  </div>
                  <Badge variant="info">{s.export_format.toUpperCase()}</Badge>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader><CardTitle>Report Export History</CardTitle></CardHeader>
          <CardContent className="space-y-2">
            {history.map((h) => (
              <div key={h.id} className="flex items-center justify-between rounded-lg border p-2.5 text-xs dark:border-slate-800">
                <span>{h.export_format.toUpperCase()} · {h.row_count} rows</span>
                <Badge variant="success">{h.status}</Badge>
              </div>
            ))}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
