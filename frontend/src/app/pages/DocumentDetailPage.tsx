import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { ChevronLeft, Download, RotateCcw, MoreVertical, FileText, AlertCircle, Construction } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Badge } from '../components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/card';
import { Progress } from '../components/ui/progress';
import { getDocument, getMarkdown, type DocumentDetail } from '../../api/documents';
import { getPipeline, type PipelineStatus, type PipelineStageDetail } from '../../api/pipeline';
import { listExtractions, type ExtractionItem } from '../../api/extractions';

const STATUS_LABELS: Record<string, string> = {
  created: '已创建',
  parsing: '解析中',
  parsed: '已解析',
  extracting: '抽取中',
  bridged: '已桥接',
  indexed: '索引完成',
  failed: '失败',
};

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function DocumentDetailPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [doc, setDoc] = useState<DocumentDetail | null>(null);
  const [pipeline, setPipeline] = useState<PipelineStatus | null>(null);
  const [extractions, setExtractions] = useState<ExtractionItem[]>([]);
  const [markdownContent, setMarkdownContent] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!id) return;
    setLoading(true);
    setError(null);
    Promise.all([
      getDocument(id).catch((e) => { setError(e.message); return null; }),
      getPipeline(id).catch(() => null),
      listExtractions(id, { page_size: 100 }).catch(() => null),
    ])
      .then(([docData, pipelineData, extData]) => {
        if (docData) setDoc(docData);
        if (pipelineData) setPipeline(pipelineData);
        if (extData) setExtractions(extData.items);
      })
      .finally(() => setLoading(false));
  }, [id]);

  const handleDownloadMarkdown = async () => {
    if (!id) return;
    try {
      const content = await getMarkdown(id);
      const blob = new Blob([content], { type: 'text/markdown' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${doc?.filename || 'document'}.md`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err: any) {
      alert(`下载失败: ${err.message}`);
    }
  };

  if (loading) {
    return (
      <div className="p-8 min-h-full flex items-center justify-center">
        <div className="text-center">
          <div className="inline-flex p-6 rounded-3xl bg-slate-800/50 backdrop-blur-xl border-2 border-cyan-500/30">
            <FileText size={48} className="text-cyan-400 animate-pulse" />
          </div>
          <p className="mt-6 text-lg font-bold text-cyan-400">加载中...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="p-8 min-h-full">
        <div className="max-w-7xl mx-auto">
          <button onClick={() => navigate('/documents')} className="flex items-center gap-2 text-cyan-400 hover:text-cyan-300 transition-colors mb-6 font-medium">
            <ChevronLeft size={20} />
            返回文档库
          </button>
          <div className="text-center py-20">
            <div className="inline-flex p-6 rounded-3xl bg-slate-800/50 backdrop-blur-xl border-2 border-red-500/30">
              <AlertCircle size={48} className="text-red-400" />
            </div>
            <p className="mt-6 text-lg font-bold text-red-400">{error}</p>
          </div>
        </div>
      </div>
    );
  }

  if (!doc) return null;

  const stageLabel = (s: string) => ({ parse: '解析', extract: '抽取', bridge: '桥接', index: '索引' }[s] || s);
  const stageColor = (s: string) => {
    const colors: Record<string, string> = { parse: 'from-blue-400 to-blue-500', extract: 'from-purple-400 to-purple-500', bridge: 'from-pink-400 to-pink-500', index: 'from-green-400 to-green-500' };
    return colors[s] || 'from-gray-400 to-gray-500';
  };

  return (
    <div className="p-8 min-h-full">
      <div className="max-w-7xl mx-auto space-y-8">
        {/* Breadcrumb */}
        <button onClick={() => navigate('/documents')} className="flex items-center gap-2 text-cyan-400 hover:text-cyan-300 transition-colors mb-2 font-medium">
          <ChevronLeft size={20} />
          返回文档库
        </button>

        {/* Header */}
        <div className="flex items-start justify-between">
          <div className="flex items-center gap-5">
            <div className="p-4 bg-gradient-to-br from-cyan-500 to-blue-600 rounded-2xl shadow-lg shadow-cyan-500/30">
              <FileText size={40} className="text-white" />
            </div>
            <div>
              <div className="flex items-center gap-3 mb-2">
                <h1 className="text-3xl font-bold text-cyan-100">{doc.filename}</h1>
                <Badge className={`bg-gradient-to-r ${doc.status === 'indexed' ? 'from-green-500 to-emerald-600' : doc.status === 'failed' ? 'from-red-500 to-pink-600' : 'from-yellow-500 to-orange-500'} text-white border-0 px-3 py-1 shadow-md font-medium`}>
                  {STATUS_LABELS[doc.status] || doc.status}
                </Badge>
              </div>
              <p className="text-sm text-cyan-400/70 flex items-center gap-3">
                {doc.page_count != null && (
                  <span className="flex items-center gap-1.5">
                    <span className="w-1.5 h-1.5 rounded-full bg-cyan-400"></span>
                    {doc.page_count} 页
                  </span>
                )}
                <span className="flex items-center gap-1.5">
                  <span className="w-1.5 h-1.5 rounded-full bg-cyan-400"></span>
                  {formatBytes(doc.size_bytes)}
                </span>
                <span className="flex items-center gap-1.5">
                  <span className="w-1.5 h-1.5 rounded-full bg-cyan-400"></span>
                  {new Date(doc.created_at).toLocaleString()}
                </span>
              </p>
            </div>
          </div>
          <div className="flex gap-3">
            <Button
              onClick={() => navigate('/qa')}
              className="bg-gradient-to-r from-purple-500 to-pink-600 hover:from-purple-600 hover:to-pink-700 shadow-lg shadow-purple-500/30 hover:shadow-xl hover:shadow-purple-500/40 transition-all hover:scale-105 text-white font-bold"
            >
              去问答
            </Button>
            <Button
              onClick={handleDownloadMarkdown}
              variant="outline"
              className="border-cyan-500/30 bg-slate-800/50 backdrop-blur-sm hover:bg-slate-700/50 hover:border-cyan-400 hover:shadow-md transition-all text-cyan-300 rounded-xl"
            >
              <Download size={16} className="mr-2" />
              下载 Markdown
            </Button>
          </div>
        </div>

        {/* Tabs */}
        <Tabs defaultValue="overview" className="space-y-8">
          <TabsList className="bg-slate-800/50 backdrop-blur-sm border border-cyan-500/20 p-1.5 rounded-xl shadow-lg">
            <TabsTrigger value="overview" className="rounded-lg data-[state=active]:bg-gradient-to-r data-[state=active]:from-cyan-500 data-[state=active]:to-blue-600 data-[state=active]:text-white data-[state=active]:shadow-md transition-all text-cyan-300">
              Overview
            </TabsTrigger>
            <TabsTrigger value="pdf" className="rounded-lg data-[state=active]:bg-gradient-to-r data-[state=active]:from-cyan-500 data-[state=active]:to-blue-600 data-[state=active]:text-white data-[state=active]:shadow-md transition-all text-cyan-300">
              PDF Viewer
            </TabsTrigger>
            <TabsTrigger value="markdown" className="rounded-lg data-[state=active]:bg-gradient-to-r data-[state=active]:from-cyan-500 data-[state=active]:to-blue-600 data-[state=active]:text-white data-[state=active]:shadow-md transition-all text-cyan-300">
              Markdown
            </TabsTrigger>
            <TabsTrigger value="extractions" className="rounded-lg data-[state=active]:bg-gradient-to-r data-[state=active]:from-cyan-500 data-[state=active]:to-blue-600 data-[state=active]:text-white data-[state=active]:shadow-md transition-all text-cyan-300">
              Extractions
            </TabsTrigger>
            <TabsTrigger value="pipeline" className="rounded-lg data-[state=active]:bg-gradient-to-r data-[state=active]:from-cyan-500 data-[state=active]:to-blue-600 data-[state=active]:text-white data-[state=active]:shadow-md transition-all text-cyan-300">
              Pipeline
            </TabsTrigger>
          </TabsList>

          <TabsContent value="overview" className="space-y-6">
            <div className="grid grid-cols-3 gap-6">
              {/* Basic Info */}
              <Card className="border-cyan-500/20 bg-slate-800/50 backdrop-blur-sm shadow-lg hover:shadow-xl transition-all rounded-2xl overflow-hidden">
                <CardHeader className="bg-gradient-to-r from-cyan-500/10 to-blue-500/10 border-b border-cyan-500/20">
                  <CardTitle className="text-base font-semibold text-cyan-200">基础信息</CardTitle>
                </CardHeader>
                <CardContent className="space-y-3 text-sm pt-6">
                  <div className="flex justify-between items-center py-2">
                    <span className="text-cyan-400/70">文件类型</span>
                    <span className="font-semibold text-cyan-100">{doc.mime_type}</span>
                  </div>
                  <div className="flex justify-between items-center py-2 border-t border-cyan-500/10">
                    <span className="text-cyan-400/70">页数</span>
                    <span className="font-semibold text-cyan-100">{doc.page_count || '-'}</span>
                  </div>
                  <div className="flex justify-between items-center py-2 border-t border-cyan-500/10">
                    <span className="text-cyan-400/70">语言</span>
                    <span className="font-semibold text-cyan-100">{doc.parser_options?.language || 'ch'}</span>
                  </div>
                  <div className="flex justify-between items-center py-2 border-t border-cyan-500/10">
                    <span className="text-cyan-400/70">上传时间</span>
                    <span className="font-semibold text-cyan-100">{new Date(doc.created_at).toLocaleString()}</span>
                  </div>
                </CardContent>
              </Card>

              {/* Entity Stats */}
              <Card className="border-cyan-500/20 bg-gradient-to-br from-slate-800/50 to-purple-900/20 backdrop-blur-sm shadow-lg hover:shadow-xl transition-all rounded-2xl overflow-hidden">
                <CardHeader className="bg-gradient-to-r from-purple-500/10 to-pink-500/10 border-b border-purple-500/20">
                  <CardTitle className="text-base font-semibold text-cyan-200">实体统计</CardTitle>
                </CardHeader>
                <CardContent className="space-y-4 pt-6">
                  {doc.stats && Object.keys(doc.stats.by_class).length > 0 ? (
                    Object.entries(doc.stats.by_class).map(([cls, count]) => {
                      const clsColors: Record<string, string> = {
                        COMPANY: 'from-green-500 to-green-600', PERSON: 'from-blue-500 to-cyan-600',
                        LOCATION: 'from-orange-500 to-amber-600', YEAR: 'from-purple-500 to-pink-600',
                      };
                      const clsLabels: Record<string, string> = {
                        COMPANY: '公', PERSON: '人', LOCATION: '地', YEAR: '年',
                      };
                      return (
                        <div key={cls} className="flex items-center justify-between p-2 rounded-lg hover:bg-cyan-500/10 transition-colors">
                          <div className="flex items-center gap-3">
                            <div className={`w-10 h-10 rounded-lg bg-gradient-to-br ${clsColors[cls] || 'from-gray-500 to-gray-600'} flex items-center justify-center shadow-md`}>
                              <span className="text-white font-bold text-sm">{clsLabels[cls] || cls[0]}</span>
                            </div>
                            <span className="text-sm font-medium text-cyan-200">{cls}</span>
                          </div>
                          <span className="font-bold text-xl text-cyan-100">{count}</span>
                        </div>
                      );
                    })
                  ) : (
                    <p className="text-cyan-400/50 text-center py-4">暂无实体数据</p>
                  )}
                  <div className="border-t border-cyan-500/10 pt-3 flex justify-between items-center">
                    <span className="text-sm text-cyan-400/70">总计</span>
                    <span className="font-bold text-xl text-cyan-100">{doc.stats?.extraction_count || 0}</span>
                  </div>
                </CardContent>
              </Card>

              {/* Processing Info */}
              <Card className="border-cyan-500/20 bg-slate-800/50 backdrop-blur-sm shadow-lg hover:shadow-xl transition-all rounded-2xl overflow-hidden">
                <CardHeader className="bg-gradient-to-r from-cyan-500/10 to-blue-500/10 border-b border-cyan-500/20">
                  <CardTitle className="text-base font-semibold text-cyan-200">处理信息</CardTitle>
                </CardHeader>
                <CardContent className="space-y-3 text-sm pt-6">
                  {pipeline ? pipeline.stages.map((s) => (
                    <div key={s.stage} className="flex justify-between items-center py-2">
                      <span className="text-cyan-400/70">{stageLabel(s.stage)}</span>
                      <span className="font-semibold text-cyan-100">
                        {s.state === 'done' ? (s.finished_at ? new Date(s.finished_at).toLocaleTimeString() : '完成') :
                         s.state === 'running' ? '运行中' :
                         s.state === 'pending' ? '等待中' :
                         s.state === 'failed' ? `失败${s.error_message ? ': ' + s.error_message : ''}` :
                         s.state || '-'}
                      </span>
                    </div>
                  )) : (
                    <p className="text-cyan-400/50 text-center py-4">暂无处理信息</p>
                  )}
                  <div className="flex justify-between items-center py-2 border-t border-cyan-500/10">
                    <span className="text-cyan-400/70">模型</span>
                    <span className="font-semibold text-cyan-100 bg-cyan-500/20 px-3 py-1 rounded-lg">{doc.parser_options?.model_version || 'pipeline'}</span>
                  </div>
                </CardContent>
              </Card>
            </div>
          </TabsContent>

          <TabsContent value="pdf">
            <Card className="border-cyan-500/20 bg-slate-800/50 backdrop-blur-sm shadow-xl rounded-2xl overflow-hidden">
              <CardContent className="p-16">
                <div className="text-center">
                  <div className="relative inline-flex p-8 rounded-3xl bg-slate-800/50 backdrop-blur-xl border-2 border-yellow-500/30">
                    <Construction size={64} className="text-yellow-400" />
                  </div>
                  <p className="text-2xl font-bold text-yellow-400 mt-6">PDF 查看器功能未开发</p>
                  <p className="text-sm text-cyan-400/50 mt-2">此功能将在后续版本中实现</p>
                </div>
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="markdown">
            <Card className="border-cyan-500/20 bg-slate-800/50 backdrop-blur-sm shadow-xl rounded-2xl overflow-hidden">
              <CardHeader className="flex flex-row items-center justify-between bg-gradient-to-r from-cyan-500/10 to-blue-500/10 border-b border-cyan-500/20">
                <CardTitle className="text-cyan-200">Markdown 内容</CardTitle>
                <Button
                  onClick={() => {
                    if (!id) return;
                    getMarkdown(id).then(setMarkdownContent).catch((e) => alert(`加载失败: ${e.message}`));
                  }}
                  variant="outline"
                  size="sm"
                  className="border-cyan-500/30 text-cyan-300 hover:bg-cyan-500/20 rounded-xl"
                >
                  <RotateCcw size={14} className="mr-2" />
                  加载全文
                </Button>
              </CardHeader>
              <CardContent className="p-12">
                {markdownContent ? (
                  <pre className="text-cyan-100 whitespace-pre-wrap font-mono text-sm leading-relaxed">{markdownContent}</pre>
                ) : (
                  <p className="text-cyan-400/70 text-center py-8">
                    点击"加载全文"按钮从后端获取 Markdown 内容
                  </p>
                )}
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="extractions">
            <Card className="border-cyan-500/20 bg-slate-800/50 backdrop-blur-sm shadow-xl rounded-2xl overflow-hidden">
              <CardHeader className="bg-gradient-to-r from-purple-500/10 to-pink-500/10 border-b border-purple-500/20">
                <CardTitle className="text-cyan-200">实体抽取结果（{extractions.length} 条）</CardTitle>
                <CardDescription className="text-cyan-400/50">按页和类型筛选</CardDescription>
              </CardHeader>
              <CardContent className="p-6">
                {extractions.length > 0 ? (
                  <div className="space-y-3 max-h-96 overflow-y-auto">
                    {extractions.map((ext) => (
                      <div key={ext.extraction_id} className="p-4 rounded-2xl bg-slate-700/30 border border-cyan-500/10 hover:border-cyan-500/30 transition-all">
                        <div className="flex items-center gap-3 mb-1">
                          <Badge variant="outline" className="border-purple-500/30 text-purple-300 font-bold px-3 py-1">{ext.extraction_class}</Badge>
                          <span className="text-xs text-cyan-400/50 font-mono">p.{ext.page_idx}</span>
                          {ext.block_type && <span className="text-xs text-cyan-400/50">{ext.block_type}</span>}
                        </div>
                        <p className="text-cyan-100 font-medium">{ext.extraction_text}</p>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="text-cyan-400/50 text-center py-8">暂无实体数据</p>
                )}
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="pipeline">
            <Card className="border-cyan-500/20 bg-slate-800/50 backdrop-blur-sm shadow-xl rounded-2xl overflow-hidden">
              <CardContent className="p-12">
                <PipelineTimeline stages={pipeline?.stages || []} />
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      </div>
    </div>
  );
}

function PipelineTimeline({ stages }: { stages: PipelineStageDetail[] }) {
  const stageColor = (s: string) => {
    const colors: Record<string, string> = { parse: 'from-blue-400 to-blue-500', extract: 'from-purple-400 to-purple-500', bridge: 'from-pink-400 to-pink-500', index: 'from-green-400 to-green-500' };
    return colors[s] || 'from-gray-400 to-gray-500';
  };
  const stageLabel = (s: string) => ({ parse: '解析', extract: '抽取', bridge: '桥接', index: '索引' }[s] || s);
  const stageState = (s: string) => {
    const states: Record<string, string> = { pending: '等待中', running: '运行中', done: '完成', failed: '失败', cancelled: '已取消' };
    return states[s] || s;
  };
  const stageStateColor = (s: string) => {
    const colors: Record<string, string> = { pending: 'from-gray-100 to-gray-200 text-gray-600', running: 'from-yellow-100 to-orange-100 text-yellow-700', done: 'from-green-100 to-emerald-100 text-green-700', failed: 'from-red-100 to-pink-100 text-red-700', cancelled: 'from-gray-100 to-gray-200 text-gray-600' };
    return colors[s] || 'from-gray-100 to-gray-200 text-gray-600';
  };

  if (stages.length === 0) {
    return <p className="text-center text-cyan-400/50 py-8">暂无 Pipeline 数据</p>;
  }

  return (
    <div className="space-y-8">
      {stages.map((stage, idx) => (
        <div key={stage.stage} className="flex gap-8">
          <div className="flex flex-col items-center">
            <div className={`w-12 h-12 rounded-xl bg-gradient-to-br ${stageColor(stage.stage)} flex items-center justify-center text-white font-bold shadow-lg`}>
              {stage.state === 'done' ? '✓' : stage.state === 'failed' ? '✗' : idx + 1}
            </div>
            {idx < stages.length - 1 && (
              <div className={`w-1 h-20 bg-gradient-to-b ${stageColor(stage.stage)} my-3 rounded-full opacity-50`}></div>
            )}
          </div>
          <div className="flex-1 pb-8">
            <div className="flex items-center justify-between mb-4">
              <div>
                <h3 className="text-xl font-bold text-cyan-100">{stageLabel(stage.stage)}</h3>
                {stage.started_at && (
                  <p className="text-sm text-cyan-400/50 mt-1">
                    开始: {new Date(stage.started_at).toLocaleTimeString()}
                    {stage.finished_at && ` · 结束: ${new Date(stage.finished_at).toLocaleTimeString()}`}
                  </p>
                )}
              </div>
              <Badge className={`bg-gradient-to-r ${stageStateColor(stage.state)} border-0 px-4 py-2 shadow-md font-semibold`}>
                {stageState(stage.state)}
              </Badge>
            </div>
            {stage.error_message && (
              <p className="text-red-400 text-sm mt-2 mb-3">{stage.error_message}</p>
            )}
            {stage.progress && (
              <Progress value={75} className="h-3 bg-slate-700 rounded-full overflow-hidden shadow-inner" />
            )}
          </div>
        </div>
      ))}
    </div>
  );
}
