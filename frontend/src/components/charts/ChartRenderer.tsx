import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { KpiCard } from "./KpiCard";
import { PivotTable } from "./PivotTable";

const PALETTE = ["#4f46e5", "#0ea5e9", "#10b981", "#f59e0b", "#ef4444", "#8b5cf6", "#ec4899"];

export type ChartType =
  | "bar"
  | "line"
  | "pie"
  | "area"
  | "scatter"
  | "heatmap"
  | "histogram"
  | "kpi"
  | "pivot"
  | "trend"
  | "comparative";

export function ChartRenderer({
  chartType,
  columns,
  rows,
}: {
  chartType: ChartType;
  columns: string[];
  rows: Record<string, unknown>[];
}) {
  if (!rows || rows.length === 0 || columns.length === 0) {
    return <p className="text-sm text-slate-500">Execute a query to render visualizations.</p>;
  }

  const numericCols = columns.filter((c) => typeof rows[0][c] === "number");
  const xKey = columns.find((c) => !numericCols.includes(c)) || columns[0];
  const yKey = numericCols[0] || columns[columns.length - 1];
  const yKey2 = numericCols[1] || yKey;

  if (chartType === "kpi") {
    const val = rows[0][yKey];
    return <KpiCard label={yKey} value={typeof val === "number" ? val.toLocaleString() : String(val ?? "-")} subtitle={`${rows.length} record(s)`} />;
  }

  if (chartType === "pivot") {
    const col2 = columns.find((c) => c !== xKey && c !== yKey) || xKey;
    return <PivotTable rows={rows} xKey={xKey} yKey={col2} valueKey={yKey} />;
  }

  if (chartType === "heatmap") {
    const col2 = columns.find((c) => c !== xKey && c !== yKey) || xKey;
    const maxVal = Math.max(...rows.map((r) => Number(r[yKey] || 0)), 1);
    return (
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
        {rows.slice(0, 16).map((r, i) => {
          const v = Number(r[yKey] || 0);
          const alpha = Math.max(0.15, Math.min(0.95, v / maxVal));
          return (
            <div
              key={i}
              style={{ backgroundColor: `rgba(79, 70, 229, ${alpha})` }}
              className="rounded-lg p-3 text-white text-xs"
            >
              <p className="font-semibold truncate">{String(r[xKey] ?? "")} · {String(r[col2] ?? "")}</p>
              <p className="font-mono mt-1">{v.toLocaleString()}</p>
            </div>
          );
        })}
      </div>
    );
  }

  if (chartType === "histogram") {
    const vals = rows.map((r) => Number(r[yKey] || 0)).filter((n) => !Number.isNaN(n));
    const min = Math.min(...vals);
    const max = Math.max(...vals);
    const bins = 6;
    const step = (max - min || 1) / bins;
    const histData = Array.from({ length: bins }, (_, idx) => {
      const lo = min + idx * step;
      const hi = lo + step;
      const count = vals.filter((v) => (idx === bins - 1 ? v >= lo && v <= hi : v >= lo && v < hi)).length;
      return { bucket: `${lo.toFixed(1)}-${hi.toFixed(1)}`, count };
    });
    return (
      <ResponsiveContainer width="100%" height={280}>
        <BarChart data={histData}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="bucket" tick={{ fontSize: 11 }} />
          <YAxis />
          <Tooltip />
          <Bar dataKey="count" fill="#4f46e5" radius={[4, 4, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    );
  }

  if (chartType === "pie") {
    return (
      <ResponsiveContainer width="100%" height={280}>
        <PieChart>
          <Pie data={rows.slice(0, 10)} dataKey={yKey} nameKey={xKey} outerRadius={100} label>
            {rows.slice(0, 10).map((_, i) => (
              <Cell key={i} fill={PALETTE[i % PALETTE.length]} />
            ))}
          </Pie>
          <Tooltip />
          <Legend />
        </PieChart>
      </ResponsiveContainer>
    );
  }

  if (chartType === "line" || chartType === "trend") {
    return (
      <ResponsiveContainer width="100%" height={280}>
        <LineChart data={rows}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey={xKey} tick={{ fontSize: 11 }} />
          <YAxis />
          <Tooltip />
          <Legend />
          <Line type="monotone" dataKey={yKey} stroke="#4f46e5" strokeWidth={2} />
        </LineChart>
      </ResponsiveContainer>
    );
  }

  if (chartType === "area") {
    return (
      <ResponsiveContainer width="100%" height={280}>
        <AreaChart data={rows}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey={xKey} tick={{ fontSize: 11 }} />
          <YAxis />
          <Tooltip />
          <Area type="monotone" dataKey={yKey} stroke="#4f46e5" fill="#c7d2fe" />
        </AreaChart>
      </ResponsiveContainer>
    );
  }

  if (chartType === "scatter") {
    return (
      <ResponsiveContainer width="100%" height={280}>
        <ScatterChart>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey={numericCols[0] || xKey} name={numericCols[0] || xKey} />
          <YAxis dataKey={yKey2} name={yKey2} />
          <Tooltip cursor={{ strokeDasharray: "3 3" }} />
          <Scatter data={rows} fill="#4f46e5" />
        </ScatterChart>
      </ResponsiveContainer>
    );
  }

  return (
    <ResponsiveContainer width="100%" height={280}>
      <BarChart data={rows}>
        <CartesianGrid strokeDasharray="3 3" />
        <XAxis dataKey={xKey} tick={{ fontSize: 11 }} />
        <YAxis />
        <Tooltip />
        <Legend />
        <Bar dataKey={yKey} fill="#4f46e5" radius={[4, 4, 0, 0]} />
        {chartType === "comparative" && yKey2 !== yKey && (
          <Bar dataKey={yKey2} fill="#0ea5e9" radius={[4, 4, 0, 0]} />
        )}
      </BarChart>
    </ResponsiveContainer>
  );
}
