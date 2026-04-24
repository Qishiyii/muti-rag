import { useState, useEffect, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Plus, Send, FileText, Loader2, Brain, Zap, Sparkles, AlertCircle, Construction, Trash2 } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Textarea } from '../components/ui/textarea';
import { Badge } from '../components/ui/badge';
import { Card } from '../components/ui/card';
import { ScrollArea } from '../components/ui/scroll-area';
import { createSession, query, listMessages, deleteSession, type QAResponse, type QAMessage } from '../../api/qa';

interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  sources?: Array<{
    documentName: string;
    page: number;
    score: number;
    extraction_class?: string;
  }>;
  usage?: { prompt_tokens?: number; completion_tokens?: number };
  latency_ms?: number;
}

interface SessionInfo {
  session_id: string;
  title?: string;
  created_at: string;
  messages: Message[];
}

function extractSources(qaResponse: QAResponse): Message['sources'] {
  return (qaResponse.sources || []).map((s) => ({
    documentName: `${s.document_id.slice(0, 8)}...`,
    page: s.page_idx,
    score: s.score,
    extraction_class: s.extraction_class,
  }));
}

export function QASessionPage() {
  const { sessionId } = useParams();
  const navigate = useNavigate();
  const [sessions, setSessions] = useState<SessionInfo[]>([]);
  const [activeSessionId, setActiveSessionId] = useState<string | null>(sessionId || null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [usage, setUsage] = useState<{ sourcesCount: number; tokens: number; latency: number } | null>(null);

  // Load messages when session changes
  useEffect(() => {
    if (activeSessionId) {
      setMessages([]);
      setUsage(null);
      listMessages(activeSessionId)
        .then((data) => {
          const msgs: Message[] = data.messages.map((m: QAMessage) => ({
            id: m.id,
            role: m.role as 'user' | 'assistant',
            content: m.content,
            sources: m.sources ? extractSources(m.sources as unknown as QAResponse) : undefined,
            usage: m.usage as { prompt_tokens?: number; completion_tokens?: number } | undefined,
            latency_ms: m.latency_ms,
          }));
          setMessages(msgs);
        })
        .catch(() => {});
    }
  }, [activeSessionId]);

  // URL param sync
  useEffect(() => {
    if (sessionId && sessionId !== activeSessionId) {
      setActiveSessionId(sessionId);
      // Also check if we have it in local sessions
      if (!sessions.find((s) => s.session_id === sessionId)) {
        setSessions((prev) => [{ session_id: sessionId, title: '加载中...', created_at: new Date().toISOString(), messages: [] }, ...prev]);
      }
    }
  }, [sessionId]);

  const handleNewSession = async () => {
    try {
      const resp = await createSession({ title: `新会话 ${new Date().toLocaleTimeString()}` });
      const newSession: SessionInfo = {
        session_id: resp.session_id,
        title: resp.title || `新会话 ${new Date().toLocaleTimeString()}`,
        created_at: resp.created_at,
        messages: [],
      };
      setSessions((prev) => [newSession, ...prev]);
      setActiveSessionId(resp.session_id);
      setMessages([]);
      setUsage(null);
      navigate(`/qa/${resp.session_id}`, { replace: true });
    } catch (err: any) {
      alert(`创建会话失败: ${err.message}`);
    }
  };

  const handleSend = async () => {
    if (!input.trim() || isLoading) return;

    let sessionToUse = activeSessionId;
    if (!sessionToUse) {
      try {
        const resp = await createSession({ title: `新会话 ${new Date().toLocaleTimeString()}` });
        sessionToUse = resp.session_id;
        setSessions((prev) => [{
          session_id: resp.session_id,
          title: resp.title || `新会话 ${new Date().toLocaleTimeString()}`,
          created_at: resp.created_at,
          messages: [],
        }, ...prev]);
        setActiveSessionId(resp.session_id);
        navigate(`/qa/${resp.session_id}`, { replace: true });
      } catch (err: any) {
        alert(`创建会话失败: ${err.message}`);
        return;
      }
    }

    const userMessage: Message = {
      id: Date.now().toString(),
      role: 'user',
      content: input,
    };

    const currentInput = input;
    setInput('');
    setMessages((prev) => [...prev, userMessage]);
    setIsLoading(true);
    setError(null);

    try {
      const resp = await query(sessionToUse, {
        question: currentInput,
        options: { top_k: 5, return_retrieval_context: true },
      });

      const assistantMsg: Message = {
        id: resp.message_id,
        role: 'assistant',
        content: resp.answer,
        sources: extractSources(resp),
        usage: resp.usage as { prompt_tokens?: number; completion_tokens?: number } | undefined,
        latency_ms: resp.latency_ms,
      };

      setMessages((prev) => [...prev, assistantMsg]);
      setUsage({
        sourcesCount: resp.sources?.length || 0,
        tokens: (resp.usage?.prompt_tokens || 0) + (resp.usage?.completion_tokens || 0),
        latency: resp.latency_ms,
      });
    } catch (err: any) {
      setError(err.message || '请求失败');
      setMessages((prev) => [...prev, {
        id: Date.now().toString(),
        role: 'assistant',
        content: `**请求失败**: ${err.message || '未知错误'}`,
      }]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleDeleteSession = async (sid: string) => {
    try {
      await deleteSession(sid);
      setSessions((prev) => prev.filter((s) => s.session_id !== sid));
      if (activeSessionId === sid) {
        setActiveSessionId(null);
        setMessages([]);
        setUsage(null);
        navigate('/qa', { replace: true });
      }
    } catch (err: any) {
      alert(`删除失败: ${err.message}`);
    }
  };

  const formatTokens = (n?: number) => {
    if (!n) return '-';
    if (n >= 1000) return `${(n / 1000).toFixed(1)}K`;
    return String(n);
  };

  return (
    <div className="h-full flex bg-gradient-to-br from-slate-900 via-purple-900 to-slate-900 relative overflow-hidden">
      {/* Session List */}
      <aside className="relative w-80 border-r border-purple-500/20 backdrop-blur-xl bg-slate-900/90 flex flex-col shadow-2xl">
        <div className="absolute inset-0 bg-gradient-to-b from-purple-500/5 via-transparent to-pink-500/5 pointer-events-none"></div>

        <div className="relative p-5 border-b border-purple-500/20 space-y-3">
          <Button
            onClick={handleNewSession}
            className="relative group w-full bg-gradient-to-r from-purple-500 via-pink-500 to-purple-600 hover:from-purple-600 hover:via-pink-600 hover:to-purple-700 shadow-2xl shadow-purple-500/50 hover:shadow-purple-500/70 transition-all hover:scale-105 rounded-2xl h-14 text-white font-black border-2 border-purple-400/30"
          >
            <Plus size={20} className="mr-2 relative" />
            <span className="relative">新建会话</span>
          </Button>

          {/* 会话列表未开发标识 */}
          <div className="flex items-center gap-2 p-2 rounded-xl bg-yellow-500/10 border border-yellow-500/30">
            <Construction size={14} className="text-yellow-400 shrink-0" />
            <span className="text-xs text-yellow-300">会话列表仅显示本地会话</span>
          </div>
        </div>

        <ScrollArea className="flex-1">
          <div className="relative p-4 space-y-2">
            {sessions.length === 0 ? (
              <div className="text-center text-purple-400/50 py-8 text-sm font-mono">
                暂无会话记录
              </div>
            ) : (
              sessions.map((s) => (
                <div key={s.session_id} className="flex items-center gap-2">
                  <button
                    onClick={() => {
                      setActiveSessionId(s.session_id);
                      navigate(`/qa/${s.session_id}`, { replace: true });
                    }}
                    className={`flex-1 relative text-left px-5 py-4 rounded-2xl text-sm font-semibold transition-all overflow-hidden ${
                      activeSessionId === s.session_id
                        ? 'bg-gradient-to-r from-purple-500 to-pink-600 text-white shadow-2xl shadow-purple-500/40'
                        : 'hover:bg-purple-500/10 text-purple-200 border border-purple-500/0 hover:border-purple-500/30'
                    }`}
                  >
                    <div className="flex items-center gap-3">
                      <Brain size={16} className="shrink-0" />
                      <span className="truncate">{s.title || '未命名会话'}</span>
                    </div>
                  </button>
                  <button
                    onClick={() => handleDeleteSession(s.session_id)}
                    className="p-2 rounded-xl hover:bg-red-500/20 text-purple-400 hover:text-red-400 transition-all shrink-0"
                  >
                    <Trash2 size={14} />
                  </button>
                </div>
              ))
            )}
          </div>
        </ScrollArea>
      </aside>

      {/* Chat Area */}
      <div className="flex-1 flex flex-col relative">
        <div className="h-px bg-gradient-to-r from-transparent via-purple-500/50 to-transparent"></div>

        {/* Messages */}
        <ScrollArea className="flex-1 p-10">
          <div className="max-w-5xl mx-auto space-y-10">
            {!activeSessionId && messages.length === 0 && (
              <div className="text-center py-20">
                <div className="relative w-32 h-32 mx-auto mb-8">
                  <div className="w-32 h-32 rounded-3xl bg-gradient-to-br from-purple-500 via-pink-500 to-purple-600 flex items-center justify-center shadow-2xl shadow-purple-500/50">
                    <Brain size={64} className="text-white" />
                  </div>
                </div>
                <p className="text-2xl font-black mb-4 bg-gradient-to-r from-purple-400 to-pink-400 bg-clip-text text-transparent">
                  Agentic-RAG 智能问答
                </p>
                <p className="text-sm text-purple-300/60 font-mono">
                  基于 LangGraph 的多轮检索增强生成
                </p>
                <div className="flex items-center justify-center gap-3 mt-8 p-3 rounded-2xl bg-yellow-500/10 border border-yellow-500/30 max-w-md mx-auto">
                  <Construction size={20} className="text-yellow-400" />
                  <span className="text-yellow-300 text-sm font-medium">流式 SSE 问答功能未开发</span>
                </div>
              </div>
            )}

            {messages.map((message) => (
              <div key={message.id}>
                {message.role === 'user' ? (
                  <div className="flex justify-end">
                    <div className="relative group bg-gradient-to-r from-purple-500 via-pink-500 to-purple-600 text-white rounded-3xl px-8 py-5 max-w-3xl shadow-2xl shadow-purple-500/40 font-semibold border-2 border-purple-400/30">
                      <div className="relative">{message.content}</div>
                    </div>
                  </div>
                ) : (
                  <div className="space-y-5">
                    <div className="relative bg-slate-800/80 backdrop-blur-xl rounded-3xl border-2 border-cyan-500/30 px-8 py-6 shadow-2xl">
                      <div className="absolute top-0 left-0 right-0 h-px bg-gradient-to-r from-transparent via-cyan-400 to-transparent"></div>

                      <div className="prose prose-lg max-w-none text-cyan-100 leading-relaxed">
                        <p className="whitespace-pre-wrap mb-0">{message.content}</p>
                      </div>
                    </div>
                    {message.sources && message.sources.length > 0 && (
                      <div className="flex flex-wrap gap-4 pl-2">
                        {message.sources.map((source, idx) => (
                          <Badge
                            key={idx}
                            variant="outline"
                            className="group relative cursor-pointer bg-gradient-to-r from-cyan-500/20 to-blue-500/20 hover:from-cyan-500/30 hover:to-blue-500/30 border-2 border-cyan-500/40 hover:border-cyan-400 hover:shadow-lg hover:shadow-cyan-500/30 transition-all px-5 py-2.5 rounded-2xl font-bold overflow-hidden"
                          >
                            <FileText size={16} className="mr-2 text-cyan-400 relative" />
                            <span className="text-cyan-200 relative">{source.documentName}</span>
                            <span className="text-cyan-400/50 mx-2 relative">·</span>
                            <span className="text-blue-400 relative">p.{source.page}</span>
                            <span className="text-cyan-400/50 mx-2 relative">·</span>
                            <span className="text-green-400 font-black relative">{source.score.toFixed(2)}</span>
                          </Badge>
                        ))}
                      </div>
                    )}
                  </div>
                )}
              </div>
            ))}

            {isLoading && (
              <div className="relative flex items-center gap-4 text-cyan-300 bg-slate-800/80 backdrop-blur-xl rounded-3xl px-8 py-5 shadow-2xl border-2 border-cyan-500/30 overflow-hidden">
                <Loader2 size={24} className="animate-spin text-cyan-400" />
                <span className="font-bold text-lg">查询中...</span>
              </div>
            )}

            {error && (
              <div className="relative flex items-center gap-4 text-red-300 bg-slate-800/80 backdrop-blur-xl rounded-3xl px-8 py-5 shadow-2xl border-2 border-red-500/30">
                <AlertCircle size={24} className="text-red-400" />
                <span className="font-bold text-lg">{error}</span>
              </div>
            )}
          </div>
        </ScrollArea>

        {/* Input Area */}
        <div className="relative border-t border-purple-500/20 backdrop-blur-xl bg-slate-900/90 p-8 shadow-2xl">
          <div className="absolute top-0 left-0 right-0 h-px bg-gradient-to-r from-transparent via-purple-400 to-transparent"></div>
          <div className="max-w-5xl mx-auto">
            <div className="flex gap-5">
              <div className="relative flex-1">
                <Textarea
                  placeholder="输入您的问题... (⌘Enter 发送)"
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' && (e.metaKey || e.ctrlKey)) {
                      handleSend();
                    }
                  }}
                  className="resize-none bg-slate-800/80 backdrop-blur-xl border-2 border-purple-500/40 focus:border-purple-400 focus:ring-4 focus:ring-purple-500/30 rounded-3xl shadow-2xl text-base text-cyan-100 placeholder:text-cyan-400/40 font-medium p-5"
                  rows={3}
                />
                <div className="absolute bottom-3 right-3 flex items-center gap-2">
                  <div className="px-3 py-1 rounded-full bg-purple-500/20 border border-purple-500/40 text-xs text-purple-300 font-mono">
                    ⌘ + ENTER
                  </div>
                </div>
              </div>
              <Button
                onClick={handleSend}
                disabled={!input.trim() || isLoading}
                size="icon"
                className="relative group h-auto aspect-square bg-gradient-to-r from-purple-500 via-pink-500 to-purple-600 hover:from-purple-600 hover:via-pink-600 hover:to-purple-700 shadow-2xl shadow-purple-500/50 hover:shadow-purple-500/70 transition-all hover:scale-110 rounded-3xl disabled:opacity-50 disabled:cursor-not-allowed border-2 border-purple-400/30 p-6"
              >
                <Send size={24} className="relative" />
              </Button>
            </div>
          </div>
        </div>
      </div>

      {/* Context Panel */}
      <aside className="relative w-96 border-l border-cyan-500/20 backdrop-blur-xl bg-slate-900/90 p-8 space-y-8 shadow-2xl">
        <div className="absolute inset-0 bg-gradient-to-b from-cyan-500/5 via-transparent to-purple-500/5 pointer-events-none"></div>

        <div className="relative">
          <div className="flex items-center gap-3 mb-6">
            <Brain size={24} className="text-cyan-400" />
            <h3 className="font-black text-xl bg-gradient-to-r from-cyan-400 to-purple-400 bg-clip-text text-transparent">上下文信息</h3>
          </div>
          <Card className="relative p-6 space-y-6 text-sm bg-slate-800/80 backdrop-blur-xl border-2 border-cyan-500/30 shadow-2xl rounded-3xl overflow-hidden">
            <div className="flex justify-between items-center py-3">
              <span className="text-cyan-300/80 font-bold uppercase tracking-wider text-xs">检索源数量</span>
              <span className="font-black text-4xl bg-gradient-to-r from-cyan-400 to-blue-400 bg-clip-text text-transparent">
                {usage?.sourcesCount ?? '-'}
              </span>
            </div>
            <div className="flex justify-between items-center py-3 border-t border-cyan-500/20">
              <span className="text-cyan-300/80 font-bold uppercase tracking-wider text-xs">Token 消耗</span>
              <span className="font-black text-4xl text-purple-400">{formatTokens(usage?.tokens)}</span>
            </div>
            <div className="flex justify-between items-center py-3 border-t border-cyan-500/20">
              <span className="text-cyan-300/80 font-bold uppercase tracking-wider text-xs">响应时间</span>
              <span className="font-black text-4xl text-green-400">
                {usage?.latency != null ? `${(usage.latency / 1000).toFixed(1)}s` : '-'}
              </span>
            </div>
          </Card>
        </div>

        {/* Streaming 未开发提示 */}
        <div className="flex items-center gap-3 p-4 rounded-2xl bg-yellow-500/10 border border-yellow-500/30">
          <Construction size={20} className="text-yellow-400" />
          <span className="text-yellow-300 text-sm font-medium">SSE 流式问答未开发（当前使用同步接口）</span>
        </div>
      </aside>
    </div>
  );
}
