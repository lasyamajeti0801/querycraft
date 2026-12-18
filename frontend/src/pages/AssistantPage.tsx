import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Bookmark, Send, Sparkles } from "lucide-react";
import { apiRequest } from "@/lib/api";
import { useToast } from "@/components/ui/toast";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { ChatThread, ChatTurn } from "@/components/assistant/ChatThread";

interface DataSourceItem {
  id: string;
  name: string;
}

interface ConversationSummary {
  id: string;
  title: string;
  is_saved: boolean;
  messages: ChatTurn[];
}

export function AssistantPage() {
  const navigate = useNavigate();
  const { notify } = useToast();
  const [sources, setSources] = useState<DataSourceItem[]>([]);
  const [datasourceId, setDatasourceId] = useState("");
  const [conversations, setConversations] = useState<ConversationSummary[]>([]);
  const [activeConvId, setActiveConvId] = useState<string | null>(null);
  const [turns, setTurns] = useState<ChatTurn[]>([]);
  const [suggestions, setSuggestions] = useState<string[]>([]);
  const [question, setQuestion] = useState("");
  const [asking, setAsking] = useState(false);

  const loadInitial = async () => {
    try {
      const [ds, convs] = await Promise.all([
        apiRequest<DataSourceItem[]>("/datasources"),
        apiRequest<ConversationSummary[]>("/assistant/conversations"),
      ]);
      setSources(ds);
      if (ds.length > 0 && !datasourceId) setDatasourceId(ds[0].id);
      setConversations(convs);
    } catch {
      // ignore unauthenticated
    }
  };

  useEffect(() => {
    loadInitial();
  }, []);

  useEffect(() => {
    const q = datasourceId ? `?datasource_id=${datasourceId}` : "";
    apiRequest<{ suggestions: string[] }>(`/assistant/suggestions${q}`)
      .then((res) => setSuggestions(res.suggestions))
      .catch(() => {});
  }, [datasourceId]);

  const askQuestion = async (promptText: string) => {
    if (!promptText.trim()) return;
    setAsking(true);
    const optimisticUser: ChatTurn = { id: `u-${Date.now()}`, role: "user", content: promptText };
    setTurns((prev) => [...prev, optimisticUser]);
    setQuestion("");

    try {
      const res = await apiRequest<{ conversation_id: string; message: ChatTurn; suggestions: string[] }>(
        "/assistant/ask",
        {
          method: "POST",
          body: JSON.stringify({
            question: promptText,
            datasource_id: datasourceId || undefined,
            conversation_id: activeConvId || undefined,
          }),
        }
      );
      setActiveConvId(res.conversation_id);
      setTurns((prev) => [...prev, res.message]);
      setSuggestions(res.suggestions || []);
      await loadInitial();
    } catch (err) {
      notify({ title: "Assistant Error", description: err instanceof Error ? err.message : "Failed", variant: "error" });
    } finally {
      setAsking(false);
    }
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    askQuestion(question);
  };

  const handleToggleSave = async (id: string) => {
    await apiRequest(`/assistant/conversations/${id}/save`, { method: "POST" });
    await loadInitial();
    notify({ title: "Conversation bookmark updated" });
  };

  return (
    <div className="grid gap-6 lg:grid-cols-4">
      <Card className="lg:col-span-1">
        <CardHeader><CardTitle className="text-sm">Conversations & Source</CardTitle></CardHeader>
        <CardContent className="space-y-4">
          <div>
            <label className="block text-xs font-medium mb-1">Target Data Source</label>
            <select
              aria-label="Assistant data source"
              value={datasourceId}
              onChange={(e) => setDatasourceId(e.target.value)}
              className="h-9 w-full rounded-lg border border-slate-300 px-2 text-xs dark:border-slate-700 dark:bg-slate-950"
            >
              <option value="">Auto / Default</option>
              {sources.map((s) => (
                <option key={s.id} value={s.id}>{s.name}</option>
              ))}
            </select>
          </div>
          <Button
            variant="outline"
            size="sm"
            className="w-full"
            onClick={() => {
              setActiveConvId(null);
              setTurns([]);
            }}
          >
            + New Exploration
          </Button>
          <div className="space-y-1.5">
            {conversations.map((c) => (
              <div key={c.id} className="flex items-center justify-between gap-1 rounded-lg border p-2 text-xs dark:border-slate-800">
                <button
                  type="button"
                  onClick={() => {
                    setActiveConvId(c.id);
                    setTurns(c.messages || []);
                  }}
                  className="truncate text-left font-medium hover:text-brand-600"
                >
                  {c.title}
                </button>
                <button
                  aria-label="Bookmark conversation"
                  onClick={() => handleToggleSave(c.id)}
                  className={c.is_saved ? "text-amber-500" : "text-slate-400"}
                >
                  <Bookmark className="h-3.5 w-3.5" />
                </button>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      <Card className="lg:col-span-3 flex flex-col min-h-[540px]">
        <CardHeader><CardTitle>AI Conversational Data Assistant</CardTitle></CardHeader>
        <CardContent className="flex flex-1 flex-col justify-between gap-4">
          <div className="space-y-4">
            {turns.length === 0 ? (
              <div className="space-y-3">
                <p className="text-sm text-slate-500">Ask any business question in plain English. Suggested questions:</p>
                <div className="flex flex-wrap gap-2">
                  {suggestions.map((s) => (
                    <button
                      key={s}
                      type="button"
                      onClick={() => askQuestion(s)}
                      className="inline-flex items-center gap-1.5 rounded-full border border-slate-300 px-3 py-1.5 text-xs hover:bg-slate-100 dark:border-slate-700 dark:hover:bg-slate-800"
                    >
                      <Sparkles className="h-3 w-3 text-brand-500" />
                      {s}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              <ChatThread
                turns={turns}
                onUseSql={(sql) => navigate("/sql-editor", { state: { sql, datasourceId } })}
              />
            )}
          </div>

          <form onSubmit={handleSubmit} className="flex gap-2 pt-2 border-t dark:border-slate-800">
            <Input
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="Ask about revenue, trends, top customers, or follow up..."
              disabled={asking}
            />
            <Button type="submit" disabled={asking}>
              <Send className="h-4 w-4" />
              {asking ? "Thinking..." : "Ask"}
            </Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
