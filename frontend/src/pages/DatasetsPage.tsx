import React, { useEffect, useState } from "react";
import { apiRequest, getAuthHeaders } from "@/lib/api";
import { useToast } from "@/components/ui/toast";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";

interface DatasetItem {
  id: string;
  name: string;
  table_name: string;
  source_format: string;
  current_version: number;
  row_count: number;
  column_count: number;
}

interface DatasetVersionItem {
  id: string;
  version_number: number;
  row_count: number;
  column_count: number;
  profile: {
    duplicate_rows: number;
    columns: { name: string; inferred_type: string; missing_count: number; unique_count: number }[];
    preview: Record<string, unknown>[];
  };
}

export function DatasetsPage() {
  const { notify } = useToast();
  const [datasets, setDatasets] = useState<DatasetItem[]>([]);
  const [name, setName] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [selectedVersions, setSelectedVersions] = useState<DatasetVersionItem[]>([]);

  const loadDatasets = async () => {
    try {
      const list = await apiRequest<DatasetItem[]>("/datasets");
      setDatasets(list);
    } catch {
      // ignore if workspace not selected
    }
  };

  useEffect(() => {
    loadDatasets();
  }, []);

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) return;
    const form = new FormData();
    form.append("name", name);
    form.append("file", file);

    const headers = getAuthHeaders();
    delete headers["Content-Type"];

    const res = await fetch("/api/v1/datasets/upload", { method: "POST", headers, body: form });
    if (!res.ok) {
      notify({ title: "Upload failed", variant: "error" });
      return;
    }
    setName("");
    setFile(null);
    notify({ title: "Dataset uploaded & profiled", variant: "success" });
    await loadDatasets();
  };

  const handleInspect = async (id: string) => {
    const versions = await apiRequest<DatasetVersionItem[]>(`/datasets/${id}/versions`);
    setSelectedVersions(versions);
  };

  const handleDelete = async (id: string) => {
    await apiRequest(`/datasets/${id}`, { method: "DELETE" });
    setSelectedVersions([]);
    notify({ title: "Dataset deleted" });
    await loadDatasets();
  };

  const latest = selectedVersions[0];

  return (
    <div className="space-y-6">
      <Card>
        <CardHeader><CardTitle>Upload CSV or Excel Dataset</CardTitle></CardHeader>
        <CardContent>
          <form onSubmit={handleUpload} className="flex flex-wrap gap-3 items-center">
            <Input className="max-w-xs" placeholder="Dataset name (e.g. Sales Q4)" value={name} onChange={(e) => setName(e.target.value)} required />
            <input
              type="file"
              accept=".csv,.xlsx,.xls"
              onChange={(e) => setFile(e.target.files?.[0] || null)}
              required
              className="text-sm"
            />
            <Button type="submit">Upload & Profile</Button>
          </form>
        </CardContent>
      </Card>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader><CardTitle>Workspace Datasets</CardTitle></CardHeader>
          <CardContent className="space-y-2">
            {datasets.map((d) => (
              <div key={d.id} className="flex items-center justify-between rounded-lg border p-3 dark:border-slate-800">
                <div>
                  <p className="font-medium text-sm">{d.name} <span className="text-xs text-slate-400">({d.table_name})</span></p>
                  <p className="text-xs text-slate-500">v{d.current_version} · {d.row_count} rows · {d.column_count} cols</p>
                </div>
                <div className="flex gap-2">
                  <Button size="sm" variant="outline" onClick={() => handleInspect(d.id)}>Profile</Button>
                  <Button size="sm" variant="danger" onClick={() => handleDelete(d.id)}>Delete</Button>
                </div>
              </div>
            ))}
          </CardContent>
        </Card>

        <Card>
          <CardHeader><CardTitle>Data Profiling & Version Preview</CardTitle></CardHeader>
          <CardContent>
            {!latest ? (
              <p className="text-sm text-slate-500">Select a dataset to view column types, missing values, duplicates, and preview rows.</p>
            ) : (
              <div className="space-y-3 text-xs">
                <div className="flex gap-2">
                  <Badge variant="info">Version {latest.version_number}</Badge>
                  <Badge variant={latest.profile.duplicate_rows > 0 ? "warning" : "success"}>
                    Duplicates: {latest.profile.duplicate_rows}
                  </Badge>
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full text-left border-collapse">
                    <thead>
                      <tr className="border-b dark:border-slate-800">
                        <th className="py-1 pr-2">Column</th>
                        <th className="py-1 pr-2">Type</th>
                        <th className="py-1 pr-2">Missing</th>
                        <th className="py-1">Unique</th>
                      </tr>
                    </thead>
                    <tbody>
                      {latest.profile.columns.map((c) => (
                        <tr key={c.name} className="border-b dark:border-slate-800">
                          <td className="py-1 pr-2 font-mono">{c.name}</td>
                          <td className="py-1 pr-2">{c.inferred_type}</td>
                          <td className="py-1 pr-2">{c.missing_count}</td>
                          <td className="py-1">{c.unique_count}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
