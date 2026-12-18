import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "@/contexts/AuthContext";
import { apiRequest } from "@/lib/api";
import { useToast } from "@/components/ui/toast";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";

export function RegisterPage() {
  const { register } = useAuth();
  const { notify } = useToast();
  const navigate = useNavigate();
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [verifyToken, setVerifyToken] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const token = await register(email, fullName, password);
      setVerifyToken(token);
      notify({ title: "Account created", description: "Verify your email to activate.", variant: "success" });
    } catch (err) {
      notify({ title: "Registration error", description: err instanceof Error ? err.message : "Failed", variant: "error" });
    }
  };

  const handleVerifyNow = async () => {
    if (!verifyToken) return;
    await apiRequest("/auth/verify-email", { method: "POST", body: JSON.stringify({ token: verifyToken }) });
    notify({ title: "Email verified", variant: "success" });
    navigate("/login");
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-50 dark:bg-slate-950 p-4">
      <Card className="w-full max-w-md">
        <CardHeader>
          <CardTitle className="text-xl">Create QueryCraft Account</CardTitle>
        </CardHeader>
        <CardContent>
          {verifyToken ? (
            <div className="space-y-4">
              <p className="text-sm text-slate-600 dark:text-slate-300">
                Verification token generated. Click below to confirm your email address.
              </p>
              <Button className="w-full" onClick={handleVerifyNow}>Verify Email & Continue</Button>
            </div>
          ) : (
            <form onSubmit={handleSubmit} className="space-y-4">
              <div>
                <label htmlFor="reg-name" className="block text-sm font-medium mb-1">Full Name</label>
                <Input id="reg-name" required value={fullName} onChange={(e) => setFullName(e.target.value)} />
              </div>
              <div>
                <label htmlFor="reg-email" className="block text-sm font-medium mb-1">Work Email</label>
                <Input id="reg-email" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
              </div>
              <div>
                <label htmlFor="reg-pass" className="block text-sm font-medium mb-1">Password (min 8 chars)</label>
                <Input id="reg-pass" type="password" minLength={8} required value={password} onChange={(e) => setPassword(e.target.value)} />
              </div>
              <Button type="submit" className="w-full">Create Account</Button>
              <p className="text-center text-xs text-slate-500">
                Already have an account? <Link to="/login" className="text-brand-600 hover:underline">Sign in</Link>
              </p>
            </form>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
