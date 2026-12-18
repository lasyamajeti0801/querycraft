import React, { useEffect, useState } from "react";
import { useAuth } from "@/contexts/AuthContext";
import { apiRequest } from "@/lib/api";
import { useToast } from "@/components/ui/toast";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";

interface SessionItem {
  id: string;
  ip_address?: string;
  user_agent?: string;
  revoked: boolean;
  created_at: string;
}

export function AccountSettingsPage() {
  const { user, refreshProfile } = useAuth();
  const { notify } = useToast();
  const [fullName, setFullName] = useState(user?.full_name || "");
  const [timezone, setTimezone] = useState(user?.timezone || "UTC");
  const [mfaSecret, setMfaSecret] = useState<string | null>(null);
  const [mfaCode, setMfaCode] = useState("");
  const [sessions, setSessions] = useState<SessionItem[]>([]);

  const loadSessions = async () => {
    try {
      const data = await apiRequest<SessionItem[]>("/auth/sessions");
      setSessions(data);
    } catch {
      // ignore unauthenticated
    }
  };

  useEffect(() => {
    if (user) {
      setFullName(user.full_name);
      setTimezone(user.timezone);
      loadSessions();
    }
  }, [user]);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiRequest("/account/me", {
      method: "PATCH",
      body: JSON.stringify({ full_name: fullName, timezone }),
    });
    await refreshProfile();
    notify({ title: "Profile updated", variant: "success" });
  };

  const handleMfaSetup = async () => {
    const res = await apiRequest<{ secret: string; provisioning_uri: string }>("/auth/mfa/setup", {
      method: "POST",
    });
    setMfaSecret(res.secret);
  };

  const handleMfaEnable = async () => {
    await apiRequest("/auth/mfa/enable", { method: "POST", body: JSON.stringify({ code: mfaCode }) });
    setMfaSecret(null);
    setMfaCode("");
    await refreshProfile();
    notify({ title: "MFA enabled", variant: "success" });
  };

  const handleRevokeSession = async (id: string) => {
    await apiRequest(`/auth/sessions/${id}`, { method: "DELETE" });
    await loadSessions();
    notify({ title: "Session revoked" });
  };

  return (
    <div className="space-y-6 max-w-3xl">
      <Card>
        <CardHeader><CardTitle>Account Profile</CardTitle></CardHeader>
        <CardContent>
          <form onSubmit={handleSave} className="space-y-4">
            <div className="flex items-center gap-2">
              <Badge variant="info">Role: {user?.role || "guest"}</Badge>
              <Badge variant={user?.is_verified ? "success" : "warning"}>
                {user?.is_verified ? "Verified" : "Unverified"}
              </Badge>
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">Full Name</label>
              <Input value={fullName} onChange={(e) => setFullName(e.target.value)} />
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">Timezone</label>
              <Input value={timezone} onChange={(e) => setTimezone(e.target.value)} />
            </div>
            <Button type="submit">Save Settings</Button>
          </form>
        </CardContent>
      </Card>

      <Card>
        <CardHeader><CardTitle>Multi-Factor Authentication (TOTP)</CardTitle></CardHeader>
        <CardContent className="space-y-3">
          <p className="text-sm text-slate-500">
            Status: <strong>{user?.mfa_enabled ? "Enabled" : "Disabled"}</strong>
          </p>
          {!user?.mfa_enabled && !mfaSecret && (
            <Button variant="outline" onClick={handleMfaSetup}>Enroll Authenticator App</Button>
          )}
          {mfaSecret && (
            <div className="space-y-2 rounded-lg border p-3 dark:border-slate-800">
              <p className="text-xs">Secret key: <code className="font-mono">{mfaSecret}</code></p>
              <div className="flex gap-2">
                <Input placeholder="Enter 6-digit code" value={mfaCode} onChange={(e) => setMfaCode(e.target.value)} />
                <Button onClick={handleMfaEnable}>Verify & Enable</Button>
              </div>
            </div>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader><CardTitle>Active Sessions</CardTitle></CardHeader>
        <CardContent className="space-y-2">
          {sessions.map((s) => (
            <div key={s.id} className="flex items-center justify-between rounded-lg border p-3 text-sm dark:border-slate-800">
              <div>
                <p className="font-medium">{s.ip_address || "Local"} — {s.revoked ? "Revoked" : "Active"}</p>
                <p className="text-xs text-slate-500 truncate max-w-md">{s.user_agent || "API Client"}</p>
              </div>
              {!s.revoked && (
                <Button size="sm" variant="outline" onClick={() => handleRevokeSession(s.id)}>Revoke</Button>
              )}
            </div>
          ))}
        </CardContent>
      </Card>
    </div>
  );
}
