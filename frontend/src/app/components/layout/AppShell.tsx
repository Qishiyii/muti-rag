import { useState, useEffect } from 'react';
import { Outlet, Link, useLocation } from 'react-router-dom';
import { FileText, MessageSquare, Network, Settings, Menu, ChevronLeft, Sparkles, Zap, Brain, Database } from 'lucide-react';
import { cn } from '../../../lib/utils';
import { getAdminStats } from '../../../api/admin';

export function AppShell() {
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [docCount, setDocCount] = useState<number | null>(null);
  const [extCount, setExtCount] = useState<number | null>(null);
  const location = useLocation();

  useEffect(() => {
    getAdminStats()
      .then((s) => { setDocCount(s.documents); setExtCount(s.extractions); })
      .catch(() => {});
  }, []);

  const navigation = [
    { name: '文档库', href: '/documents', icon: Database, gradient: 'from-cyan-500 to-blue-600' },
    { name: 'QA 问答', href: '/qa', icon: Brain, gradient: 'from-purple-500 to-pink-600' },
    { name: '知识图谱', href: '/graph', icon: Network, gradient: 'from-green-500 to-emerald-600' },
    { name: '系统管理', href: '/admin', icon: Settings, gradient: 'from-orange-500 to-red-600' },
  ];

  return (
    <div className="h-screen flex flex-col bg-gradient-to-br from-slate-900 via-purple-900 to-slate-900">
      {/* Animated background */}
      <div className="fixed inset-0 overflow-hidden pointer-events-none">
        <div className="absolute top-0 left-1/4 w-96 h-96 bg-blue-500/20 rounded-full blur-3xl animate-pulse"></div>
        <div className="absolute bottom-0 right-1/4 w-96 h-96 bg-purple-500/20 rounded-full blur-3xl animate-pulse" style={{ animationDelay: '1s' }}></div>
        <div className="absolute top-1/2 left-1/2 w-96 h-96 bg-cyan-500/10 rounded-full blur-3xl animate-pulse" style={{ animationDelay: '2s' }}></div>
      </div>

      {/* Topbar */}
      <header className="relative h-16 border-b border-cyan-500/20 backdrop-blur-xl bg-slate-900/80 shadow-lg shadow-cyan-500/10 flex items-center px-6">
        <div className="absolute inset-0 bg-gradient-to-r from-cyan-500/5 via-purple-500/5 to-pink-500/5"></div>
        <button
          onClick={() => setSidebarCollapsed(!sidebarCollapsed)}
          className="relative p-2 hover:bg-cyan-500/20 rounded-lg mr-3 transition-all hover:scale-105 active:scale-95 border border-cyan-500/30 group"
        >
          <div className="absolute inset-0 bg-gradient-to-r from-cyan-500/20 to-blue-500/20 rounded-lg opacity-0 group-hover:opacity-100 transition-opacity blur"></div>
          {sidebarCollapsed ? <Menu size={20} className="text-cyan-400 relative" /> : <ChevronLeft size={20} className="text-cyan-400 relative" />}
        </button>
        <div className="relative flex items-center gap-4">
          <div className="relative w-12 h-12 rounded-xl bg-gradient-to-br from-cyan-500 via-blue-500 to-purple-600 flex items-center justify-center shadow-lg shadow-cyan-500/50 animate-pulse">
            <div className="absolute inset-0 bg-gradient-to-br from-cyan-500 to-purple-600 rounded-xl blur opacity-60"></div>
            <Zap size={24} className="text-white relative animate-pulse" />
          </div>
          <div>
            <h1 className="text-xl font-bold bg-gradient-to-r from-cyan-400 via-blue-400 to-purple-400 bg-clip-text text-transparent">
              多模态 RAG 智能问答系统
            </h1>
            <p className="text-xs text-cyan-400/70 font-mono">MULTIMODAL RAG SYSTEM v2.0</p>
          </div>
        </div>
        {/* Decorative tech lines */}
        <div className="absolute top-0 right-0 w-64 h-px bg-gradient-to-l from-transparent via-cyan-500/50 to-transparent"></div>
        <div className="absolute bottom-0 left-0 w-64 h-px bg-gradient-to-r from-transparent via-purple-500/50 to-transparent"></div>
      </header>

      <div className="flex-1 flex overflow-hidden relative">
        {/* Sidebar */}
        <aside
          className={cn(
            'relative border-r border-cyan-500/20 backdrop-blur-xl bg-slate-900/90 transition-all duration-300 shadow-lg shadow-cyan-500/10',
            sidebarCollapsed ? 'w-20' : 'w-72'
          )}
        >
          {/* Sidebar glow effect */}
          <div className="absolute inset-0 bg-gradient-to-b from-cyan-500/5 via-transparent to-purple-500/5 pointer-events-none"></div>

          <nav className="relative p-4 space-y-3 mt-4">
            {navigation.map((item) => {
              const Icon = item.icon;
              const isActive = location.pathname.startsWith(item.href);

              return (
                <Link
                  key={item.name}
                  to={item.href}
                  className={cn(
                    'group relative flex items-center gap-4 px-4 py-4 rounded-xl text-sm font-bold transition-all duration-300 overflow-hidden',
                    isActive
                      ? 'text-white scale-105'
                      : 'text-cyan-300/70 hover:text-cyan-300 hover:scale-102'
                  )}
                  title={sidebarCollapsed ? item.name : undefined}
                >
                  {/* Active background */}
                  {isActive && (
                    <>
                      <div className={`absolute inset-0 bg-gradient-to-r ${item.gradient} opacity-100`}></div>
                      <div className={`absolute inset-0 bg-gradient-to-r ${item.gradient} blur-xl opacity-60`}></div>
                    </>
                  )}

                  {/* Hover background */}
                  {!isActive && (
                    <div className="absolute inset-0 bg-gradient-to-r from-cyan-500/10 to-blue-500/10 opacity-0 group-hover:opacity-100 transition-opacity"></div>
                  )}

                  {/* Icon with glow */}
                  <div className="relative">
                    <Icon size={22} className="shrink-0 relative z-10" />
                    {isActive && (
                      <div className={`absolute inset-0 blur-md bg-gradient-to-r ${item.gradient}`}></div>
                    )}
                  </div>

                  {!sidebarCollapsed && (
                    <span className="relative z-10 tracking-wide">{item.name}</span>
                  )}

                  {/* Active indicator */}
                  {isActive && (
                    <div className="absolute right-0 top-1/2 -translate-y-1/2 w-1 h-8 bg-white rounded-l-full"></div>
                  )}
                </Link>
              );
            })}
          </nav>

          {/* Decorative bottom accent */}
          {!sidebarCollapsed && (
            <div className="absolute bottom-8 left-4 right-4 p-4 rounded-xl bg-gradient-to-br from-cyan-500/10 to-purple-500/10 border border-cyan-500/20">
              <div className="flex items-center gap-3 mb-2">
                <div className="w-2 h-2 rounded-full bg-green-500 animate-pulse shadow-lg shadow-green-500/50"></div>
                <span className="text-xs font-mono text-cyan-400">SYSTEM ONLINE</span>
              </div>
              <div className="text-xs text-cyan-300/50 font-mono">
                {docCount != null ? `${docCount} docs` : '...'} • {extCount != null ? `${(extCount / 1000).toFixed(1)}K entities` : '...'}
              </div>
            </div>
          )}
        </aside>

        {/* Main content */}
        <main className="flex-1 overflow-auto relative">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
