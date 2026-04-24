import { useState, useEffect } from 'react';
import { Download, RotateCcw, ZoomIn, ZoomOut, Network, GitBranch, Share2, Sparkles, AlertCircle, Cpu, Construction } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Badge } from '../components/ui/badge';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '../components/ui/select';
import { Checkbox } from '../components/ui/checkbox';
import { getAdminStats, type AdminStats } from '../../api/admin';
import { listExtractions } from '../../api/extractions';

export function GraphPage() {
  const [stats, setStats] = useState<AdminStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setLoading(true);
    setError(null);
    getAdminStats()
      .then(setStats)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="h-full flex flex-col bg-gradient-to-br from-slate-900 via-green-900/20 to-slate-900 relative overflow-hidden">
      {/* Animated background */}
      <div className="absolute inset-0 overflow-hidden pointer-events-none">
        <div className="absolute top-1/4 left-10 w-96 h-96 bg-green-500/10 rounded-full blur-3xl animate-pulse"></div>
        <div className="absolute bottom-1/4 right-10 w-96 h-96 bg-emerald-500/10 rounded-full blur-3xl animate-pulse" style={{ animationDelay: '2s' }}></div>
      </div>

      {/* Toolbar */}
      <div className="relative border-b border-green-500/20 backdrop-blur-xl bg-slate-900/80 p-6 shadow-2xl">
        <div className="absolute top-0 left-0 right-0 h-px bg-gradient-to-r from-transparent via-green-400 to-transparent"></div>

        <div className="max-w-7xl mx-auto flex items-center justify-between">
          <div className="flex items-center gap-6">
            <div className="relative">
              <div className="w-20 h-20 rounded-2xl bg-gradient-to-br from-green-500 via-emerald-500 to-green-600 flex items-center justify-center shadow-2xl shadow-green-500/50">
                <GitBranch size={40} className="text-white" />
                <div className="absolute inset-0 bg-gradient-to-br from-green-500 to-emerald-600 rounded-2xl blur-xl opacity-50"></div>
              </div>
              <div className="absolute -top-2 -right-2">
                <Share2 size={20} className="text-green-400 animate-pulse" />
              </div>
            </div>
            <div>
              <h1 className="text-5xl font-black bg-gradient-to-r from-green-400 via-emerald-400 to-cyan-400 bg-clip-text text-transparent mb-2">
                知识图谱
              </h1>
              <p className="text-sm text-green-300/70 font-mono uppercase tracking-wider">KNOWLEDGE GRAPH VISUALIZATION</p>
            </div>
          </div>
        </div>
      </div>

      {/* Main Content */}
      <div className="flex-1 relative overflow-hidden">
        <div className="absolute inset-0 opacity-20" style={{
          backgroundImage: 'linear-gradient(rgba(16, 185, 129, 0.3) 1px, transparent 1px), linear-gradient(90deg, rgba(16, 185, 129, 0.3) 1px, transparent 1px)',
          backgroundSize: '60px 60px'
        }}></div>

        <div className="absolute inset-0 flex items-center justify-center">
          {loading ? (
            <div className="text-center">
              <div className="inline-flex p-6 rounded-3xl bg-slate-800/50 backdrop-blur-xl border-2 border-green-500/30">
                <Cpu size={48} className="text-green-400 animate-spin" />
              </div>
              <p className="mt-6 text-lg font-bold text-green-400">加载中...</p>
            </div>
          ) : error ? (
            <div className="text-center">
              <div className="inline-flex p-6 rounded-3xl bg-slate-800/50 backdrop-blur-xl border-2 border-red-500/30">
                <AlertCircle size={48} className="text-red-400" />
              </div>
              <p className="mt-6 text-lg font-bold text-red-400">{error}</p>
            </div>
          ) : (
            <div className="text-center relative z-10">
              {/* 未开发标识 */}
              <div className="flex items-center justify-center gap-3 mb-8 p-4 rounded-2xl bg-yellow-500/10 border border-yellow-500/30 max-w-lg mx-auto">
                <Construction size={24} className="text-yellow-400" />
                <span className="text-yellow-300 font-bold text-lg">知识图谱可视化功能未开发</span>
              </div>

              <div className="relative w-40 h-40 mx-auto mb-12">
                <div className="w-40 h-40 rounded-3xl bg-gradient-to-br from-green-500 via-emerald-500 to-cyan-500 flex items-center justify-center shadow-2xl shadow-green-500/50 animate-pulse">
                  <Network size={80} className="text-white" />
                  <div className="absolute inset-0 bg-gradient-to-br from-green-500 to-cyan-500 rounded-3xl blur-2xl opacity-50"></div>
                </div>
              </div>

              <p className="text-3xl font-black mb-4 bg-gradient-to-r from-green-400 to-cyan-400 bg-clip-text text-transparent">
                知识图谱可视化
              </p>
              <p className="text-sm text-green-300/60 font-mono mb-16 uppercase tracking-wider">
                D3.js Force-Directed Graph Network
              </p>

              {/* Entity Type Stats */}
              <div className="flex items-center justify-center gap-10">
                <div className="relative group flex flex-col items-center gap-4 p-6 rounded-3xl bg-slate-800/80 backdrop-blur-xl border-2 border-green-500/30 shadow-2xl hover:shadow-green-500/30 transition-all hover:scale-105">
                  <div className="absolute inset-0 bg-gradient-to-br from-green-500/5 to-emerald-500/5 rounded-3xl"></div>
                  <div className="relative w-16 h-16 rounded-2xl bg-gradient-to-br from-green-500 to-emerald-600 flex items-center justify-center shadow-lg shadow-green-500/50">
                    <span className="text-white font-black text-2xl">公</span>
                  </div>
                  <span className="text-sm font-bold text-green-400 uppercase tracking-wider relative">公司</span>
                  <span className="text-4xl font-black bg-gradient-to-r from-green-400 to-emerald-400 bg-clip-text text-transparent relative">
                    {stats?.extractions || 0}
                  </span>
                </div>

                <div className="relative group flex flex-col items-center gap-4 p-6 rounded-3xl bg-slate-800/80 backdrop-blur-xl border-2 border-yellow-500/30 shadow-2xl hover:shadow-yellow-500/30 transition-all hover:scale-105">
                  <div className="absolute inset-0 bg-gradient-to-br from-yellow-500/5 to-amber-500/5 rounded-3xl"></div>
                  <div className="relative w-16 h-16 rounded-2xl bg-gradient-to-br from-yellow-500 to-amber-600 flex items-center justify-center shadow-lg shadow-yellow-500/50">
                    <Construction size={32} className="text-white" />
                  </div>
                  <span className="text-sm font-bold text-yellow-400 uppercase tracking-wider relative">按类型</span>
                  <span className="text-2xl font-black bg-gradient-to-r from-yellow-400 to-amber-400 bg-clip-text text-transparent relative">
                    未支持
                  </span>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Legend */}
      <div className="relative border-t border-green-500/20 backdrop-blur-xl bg-slate-900/90 p-6 shadow-2xl">
        <div className="absolute top-0 left-0 right-0 h-px bg-gradient-to-r from-transparent via-green-400 to-transparent"></div>
        <div className="max-w-7xl mx-auto flex items-center gap-6">
          <span className="text-sm font-black text-green-400 uppercase tracking-wider font-mono">系统状态:</span>
          <span className="text-sm text-green-300/70">
            总实体数: <span className="font-bold text-green-300">{stats?.extractions || 0}</span>
            &nbsp;&nbsp;|&nbsp;&nbsp;
            FAISS 向量: <span className="font-bold text-green-300">{stats?.faiss_size || 0}</span>
          </span>
        </div>
      </div>
    </div>
  );
}
