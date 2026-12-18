import { Expand, RefreshCw } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

export function DashboardToolbar({
  dateFrom,
  dateTo,
  segmentFilter,
  refreshSeconds,
  onDateFromChange,
  onDateToChange,
  onSegmentChange,
  onRefreshSecondsChange,
  onManualRefresh,
  onToggleFullscreen,
}: {
  dateFrom: string;
  dateTo: string;
  segmentFilter: string;
  refreshSeconds: number;
  onDateFromChange: (val: string) => void;
  onDateToChange: (val: string) => void;
  onSegmentChange: (val: string) => void;
  onRefreshSecondsChange: (sec: number) => void;
  onManualRefresh: () => void;
  onToggleFullscreen: () => void;
}) {
  return (
    <div className="flex flex-wrap items-center gap-3 rounded-xl border border-slate-200 bg-white p-3 dark:border-slate-800 dark:bg-slate-900">
      <div className="flex items-center gap-1.5 text-xs">
        <span className="text-slate-500">From:</span>
        <Input type="date" value={dateFrom} onChange={(e) => onDateFromChange(e.target.value)} className="h-8 w-36" />
      </div>
      <div className="flex items-center gap-1.5 text-xs">
        <span className="text-slate-500">To:</span>
        <Input type="date" value={dateTo} onChange={(e) => onDateToChange(e.target.value)} className="h-8 w-36" />
      </div>
      <Input
        placeholder="Filter segment/region..."
        value={segmentFilter}
        onChange={(e) => onSegmentChange(e.target.value)}
        className="h-8 w-44"
      />
      <select
        aria-label="Auto refresh interval"
        value={refreshSeconds}
        onChange={(e) => onRefreshSecondsChange(Number(e.target.value))}
        className="h-8 rounded-lg border border-slate-300 px-2 text-xs dark:border-slate-700 dark:bg-slate-950"
      >
        <option value={0}>Auto-refresh: Off</option>
        <option value={30}>Every 30s</option>
        <option value={60}>Every 1m</option>
        <option value={300}>Every 5m</option>
      </select>
      <Button size="sm" variant="outline" onClick={onManualRefresh}>
        <RefreshCw className="h-3.5 w-3.5" /> Refresh
      </Button>
      <Button size="sm" variant="secondary" onClick={onToggleFullscreen}>
        <Expand className="h-3.5 w-3.5" /> Fullscreen
      </Button>
    </div>
  );
}
