import { useState, useEffect } from 'react';
import { Activity, Database, HardDrive, Cpu, CheckCircle2, XCircle, AlertCircle, Construction } from 'lucide-react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/card';
import { Progress } from '../components/ui/progress';
import { Badge } from '../components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import { getHealth, getReady, getAdminStats, getMineruQuota, getAdminModels, type HealthResponse, type ReadyResponse, type AdminStats, type MineruQuota, type AdminModels } from '../../api/admin';

function StatusBadge({ ok }: { ok: boolean }) {
  return ok
    ? <Badge className="bg-gradient-to-r from-green-100 to-emerald-100 text-green-700 border-0 px-3 py-1.5 shadow-md font-semibold">
        <CheckCircle2 size={14} className="mr-1.5" />正常
      </Badge>
    : <Badge className="bg-gradient-to-r from-red-100 to-pink-100 text-red-700 border-0 px-3 py-1.5 shadow-md font-semibold">
        <XCircle size={14} className="mr-1.5" />异常
      </Badge>;
}

export function AdminPage() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [ready, setReady] = useState<ReadyResponse | null>(null);
  const [stats, setStats] = useState<AdminStats | null>(null);
  const [quota, setQuota] = useState<MineruQuota | null>(null);
  const [models, setModels] = useState<AdminModels | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setLoading(true);
    setError(null);
    Promise.all([
      getHealth().catch(() => null),
      getReady().catch(() => null),
      getAdminStats().catch(() => null),
      getMineruQuota().catch(() => null),
      getAdminModels().catch(() => null),
    ])
      .then(([h, r, s, q, m]) => {
        setHealth(h);
        setReady(r);
        setStats(s);
        setQuota(q);
        setModels(m);
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="p-8 min-h-full flex items-center justify-center">
        <div className="text-center">
          <div className="inline-flex p-6 rounded-3xl bg-slate-800/50 backdrop-blur-xl border-2 border-cyan-500/30">
            <Cpu size={48} className="text-cyan-400 animate-spin" />
          </div>
          <p className="mt-6 text-lg font-bold text-cyan-400">加载中...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="p-8 min-h-full flex items-center justify-center">
        <div className="text-center">
          <div className="inline-flex p-6 rounded-3xl bg-slate-800/50 backdrop-blur-xl border-2 border-red-500/30">
            <AlertCircle size={48} className="text-red-400" />
          </div>
          <p className="mt-6 text-lg font-bold text-red-400">{error}</p>
        </div>
      </div>
    );
  }

  return (
    <div className="p-8 min-h-full">
      <div className="max-w-7xl mx-auto space-y-8">
        <div>
          <h1 className="text-4xl font-bold bg-gradient-to-r from-cyan-400 to-purple-400 bg-clip-text text-transparent mb-2">
            系统管理
          </h1>
          <p className="text-cyan-400/50">监控系统状态和资源使用情况</p>
        </div>

        <Tabs defaultValue="health" className="space-y-8">
          <TabsList className="bg-slate-800/50 backdrop-blur-sm border border-cyan-500/20 p-1.5 rounded-xl shadow-lg">
            <TabsTrigger value="health" className="rounded-lg data-[state=active]:bg-gradient-to-r data-[state=active]:from-cyan-500 data-[state=active]:to-blue-600 data-[state=active]:text-white data-[state=active]:shadow-md transition-all text-cyan-300">
              Health
            </TabsTrigger>
            <TabsTrigger value="quota" className="rounded-lg data-[state=active]:bg-gradient-to-r data-[state=active]:from-cyan-500 data-[state=active]:to-blue-600 data-[state=active]:text-white data-[state=active]:shadow-md transition-all text-cyan-300">
              Quota
            </TabsTrigger>
            <TabsTrigger value="stats" className="rounded-lg data-[state=active]:bg-gradient-to-r data-[state=active]:from-cyan-500 data-[state=active]:to-blue-600 data-[state=active]:text-white data-[state=active]:shadow-md transition-all text-cyan-300">
              Stats
            </TabsTrigger>
            <TabsTrigger value="models" className="rounded-lg data-[state=active]:bg-gradient-to-r data-[state=active]:from-cyan-500 data-[state=active]:to-blue-600 data-[state=active]:text-white data-[state=active]:shadow-md transition-all text-cyan-300">
              Models
            </TabsTrigger>
          </TabsList>

          <TabsContent value="health" className="space-y-6">
            <div className="grid grid-cols-2 gap-6">
              <Card className="border-cyan-500/20 bg-gradient-to-br from-slate-800/50 to-blue-900/20 backdrop-blur-sm shadow-xl hover:shadow-2xl transition-all rounded-2xl overflow-hidden">
                <CardHeader className="bg-gradient-to-r from-blue-500/10 to-cyan-500/10 border-b border-blue-500/20">
                  <CardTitle className="text-lg flex items-center justify-between">
                    <span className="font-bold text-cyan-200">Application</span>
                    <StatusBadge ok={health?.status === 'ok'} />
                  </CardTitle>
                </CardHeader>
                <CardContent className="pt-6">
                  <div className="space-y-4 text-sm">
                    <div className="flex justify-between items-center py-2">
                      <span className="text-cyan-400/70 font-medium">状态</span>
                      <span className="font-bold text-cyan-100">{health?.status || '-'}</span>
                    </div>
                    <div className="flex justify-between items-center py-2 border-t border-cyan-500/10">
                      <span className="text-cyan-400/70 font-medium">环境</span>
                      <span className="font-bold text-cyan-100">{health?.app_env || '-'}</span>
                    </div>
                    <div className="flex justify-between items-center py-2 border-t border-cyan-500/10">
                      <span className="text-cyan-400/70 font-medium">LLM 模式</span>
                      <span className="font-bold text-cyan-100">{health?.llm_mock ? 'Mock' : '生产'}</span>
                    </div>
                    <div className="flex justify-between items-center py-2 border-t border-cyan-500/10">
                      <span className="text-cyan-400/70 font-medium">MinerU</span>
                      <span className="font-bold text-cyan-100">{health?.mineru_mock ? 'Mock' : '生产'}</span>
                    </div>
                  </div>
                </CardContent>
              </Card>

              <Card className="border-cyan-500/20 bg-gradient-to-br from-slate-800/50 to-red-900/20 backdrop-blur-sm shadow-xl hover:shadow-2xl transition-all rounded-2xl overflow-hidden">
                <CardHeader className="bg-gradient-to-r from-red-500/10 to-orange-500/10 border-b border-red-500/20">
                  <CardTitle className="text-lg flex items-center justify-between">
                    <span className="font-bold text-cyan-200">Readiness</span>
                    <StatusBadge ok={ready?.status === 'ok'} />
                  </CardTitle>
                </CardHeader>
                <CardContent className="pt-6">
                  <div className="space-y-4 text-sm">
                    <div className="flex justify-between items-center py-2">
                      <span className="text-cyan-400/70 font-medium">状态</span>
                      <span className="font-bold text-cyan-100">{ready?.status || '-'}</span>
                    </div>
                    <div className="flex justify-between items-center py-2 border-t border-cyan-500/10">
                      <span className="text-cyan-400/70 font-medium">Database</span>
                      <StatusBadge ok={ready?.db ?? false} />
                    </div>
                    <div className="flex justify-between items-center py-2 border-t border-cyan-500/10">
                      <span className="text-cyan-400/70 font-medium">FAISS 大小</span>
                      <span className="font-bold text-cyan-100">{ready ? `${ready.faiss_size} 向量` : '-'}</span>
                    </div>
                    <div className="flex justify-between items-center py-2 border-t border-cyan-500/10">
                      <span className="text-cyan-400/70 font-medium">存储根目录</span>
                      <span className="font-bold text-cyan-100 text-xs truncate max-w-[200px]">{ready?.storage_root || '-'}</span>
                    </div>
                  </div>
                </CardContent>
              </Card>
            </div>

            {/* 模型切换功能未开发标识 */}
            <div className="flex items-center gap-3 p-4 rounded-2xl bg-yellow-500/10 border border-yellow-500/30">
              <Construction size={20} className="text-yellow-400" />
              <span className="text-yellow-300 font-medium">模型热切换功能未开发</span>
            </div>
          </TabsContent>

          <TabsContent value="quota" className="space-y-6">
            <Card className="border-cyan-500/20 bg-slate-800/50 backdrop-blur-sm shadow-xl rounded-2xl overflow-hidden">
              <CardHeader className="bg-gradient-to-r from-blue-500/10 to-indigo-500/10 border-b border-blue-500/20">
                <CardTitle className="text-xl font-bold text-cyan-200">MinerU 每日配额</CardTitle>
                <CardDescription className="text-cyan-400/50">每租户 1000 页/天，北京时间 00:00 重置</CardDescription>
              </CardHeader>
              <CardContent className="space-y-6 pt-8">
                {quota ? (
                  <>
                    <div>
                      <div className="flex justify-between mb-3 text-sm">
                        <span className="text-cyan-400/70 font-medium">已使用</span>
                        <span className="font-bold text-xl text-cyan-100">{quota.used_today} / {quota.daily_limit} 页</span>
                      </div>
                      <Progress value={(quota.used_today / quota.daily_limit) * 100} className="h-4 bg-slate-700 rounded-full overflow-hidden shadow-inner" />
                    </div>
                    <div className="grid grid-cols-3 gap-6 text-sm pt-4">
                      <div className="p-4 rounded-2xl bg-gradient-to-br from-blue-500/10 to-cyan-500/10 border border-blue-500/20">
                        <p className="text-cyan-400/70 mb-2 font-medium">剩余配额</p>
                        <p className="text-3xl font-bold text-blue-400">{quota.remaining}</p>
                      </div>
                      <div className="p-4 rounded-2xl bg-gradient-to-br from-purple-500/10 to-pink-500/10 border border-purple-500/20">
                        <p className="text-cyan-400/70 mb-2 font-medium">Mock 模式</p>
                        <p className="text-3xl font-bold text-purple-400">{quota.mock_mode ? '是' : '否'}</p>
                      </div>
                      <div className="p-4 rounded-2xl bg-gradient-to-br from-green-500/10 to-emerald-500/10 border border-green-500/20">
                        <p className="text-cyan-400/70 mb-2 font-medium">日上限</p>
                        <p className="text-3xl font-bold text-green-400">{quota.daily_limit}</p>
                      </div>
                    </div>
                  </>
                ) : (
                  <p className="text-cyan-400/50 text-center py-4">加载失败</p>
                )}
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="stats" className="space-y-6">
            <div className="grid grid-cols-4 gap-6">
              <Card className="border-cyan-500/20 bg-gradient-to-br from-blue-500/10 to-cyan-500/10 shadow-xl hover:shadow-2xl transition-all rounded-2xl overflow-hidden">
                <CardHeader>
                  <CardTitle className="text-sm text-cyan-400/70 font-semibold">总文档数</CardTitle>
                </CardHeader>
                <CardContent>
                  <p className="text-4xl font-bold bg-gradient-to-r from-blue-400 to-cyan-400 bg-clip-text text-transparent">{stats?.documents || 0}</p>
                </CardContent>
              </Card>

              <Card className="border-cyan-500/20 bg-gradient-to-br from-purple-500/10 to-pink-500/10 shadow-xl hover:shadow-2xl transition-all rounded-2xl overflow-hidden">
                <CardHeader>
                  <CardTitle className="text-sm text-cyan-400/70 font-semibold">总实体数</CardTitle>
                </CardHeader>
                <CardContent>
                  <p className="text-4xl font-bold bg-gradient-to-r from-purple-400 to-pink-400 bg-clip-text text-transparent">{stats?.extractions || 0}</p>
                </CardContent>
              </Card>

              <Card className="border-cyan-500/20 bg-gradient-to-br from-orange-500/10 to-amber-500/10 shadow-xl hover:shadow-2xl transition-all rounded-2xl overflow-hidden">
                <CardHeader>
                  <CardTitle className="text-sm text-cyan-400/70 font-semibold">FAISS 索引</CardTitle>
                </CardHeader>
                <CardContent>
                  <p className="text-4xl font-bold bg-gradient-to-r from-orange-400 to-amber-400 bg-clip-text text-transparent">{stats?.faiss_size || 0}</p>
                  <p className="text-xs text-cyan-400/50 mt-2">向量</p>
                </CardContent>
              </Card>

              <Card className="border-cyan-500/20 bg-gradient-to-br from-green-500/10 to-emerald-500/10 shadow-xl hover:shadow-2xl transition-all rounded-2xl overflow-hidden">
                <CardHeader>
                  <CardTitle className="text-sm text-cyan-400/70 font-semibold">待处理任务</CardTitle>
                </CardHeader>
                <CardContent>
                  <p className="text-4xl font-bold bg-gradient-to-r from-green-400 to-emerald-400 bg-clip-text text-transparent">{stats?.pending_or_running_tasks || 0}</p>
                </CardContent>
              </Card>
            </div>

            {/* 索引重建未开发标识 */}
            <div className="flex items-center gap-3 p-4 rounded-2xl bg-yellow-500/10 border border-yellow-500/30">
              <Construction size={20} className="text-yellow-400" />
              <span className="text-yellow-300 font-medium">全量索引重建功能未开发</span>
            </div>
          </TabsContent>

          <TabsContent value="models" className="space-y-6">
            <Card className="border-cyan-500/20 bg-slate-800/50 backdrop-blur-sm shadow-xl rounded-2xl overflow-hidden">
              <CardHeader className="bg-gradient-to-r from-indigo-500/10 to-purple-500/10 border-b border-indigo-500/20">
                <CardTitle className="text-xl font-bold text-cyan-200">LLM 模型配置</CardTitle>
              </CardHeader>
              <CardContent className="space-y-5 pt-8">
                {models ? (
                  <>
                    <div className="flex items-center justify-between py-4 px-5 border-b border-cyan-500/10 rounded-xl hover:bg-cyan-500/10 transition-colors">
                      <div>
                        <p className="font-bold text-lg text-cyan-100">{models.llm.model_id}</p>
                        <p className="text-sm text-cyan-400/50 mt-1">提供商: {models.llm.provider}</p>
                      </div>
                      <Badge className={`border-0 px-4 py-2 shadow-md font-semibold ${models.llm.configured ? 'bg-gradient-to-r from-green-100 to-emerald-100 text-green-700' : 'bg-gradient-to-r from-yellow-100 to-orange-100 text-yellow-700'}`}>
                        {models.llm.configured ? '已配置' : '未配置（Mock 模式）'}
                      </Badge>
                    </div>
                    <div className="flex items-center justify-between py-4 px-5 rounded-xl hover:bg-cyan-500/10 transition-colors">
                      <div>
                        <p className="font-bold text-lg text-cyan-100">Embedding</p>
                        <p className="text-sm text-cyan-400/50 mt-1">{models.embedding.provider} ({models.embedding.dim}维) - {models.embedding.note}</p>
                      </div>
                      <Badge className="bg-gradient-to-r from-indigo-100 to-purple-100 text-indigo-700 border-0 px-4 py-2 shadow-md font-semibold">
                        当前使用
                      </Badge>
                    </div>
                    <div className="flex items-center justify-between py-4 px-5 rounded-xl border border-cyan-500/10">
                      <div>
                        <p className="font-bold text-lg text-cyan-100">MinerU</p>
                        <p className="text-sm text-cyan-400/50 mt-1">版本: {models.mineru.model_version} / 语言: {models.mineru.language}</p>
                      </div>
                      <Badge className={`border-0 px-4 py-2 shadow-md font-semibold ${models.mineru.configured ? 'bg-gradient-to-r from-green-100 to-emerald-100 text-green-700' : 'bg-gradient-to-r from-yellow-100 to-orange-100 text-yellow-700'}`}>
                        {models.mineru.configured ? '已配置' : '未配置（Mock 模式）'}
                      </Badge>
                    </div>
                  </>
                ) : (
                  <p className="text-cyan-400/50 text-center py-4">加载失败</p>
                )}
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      </div>
    </div>
  );
}
