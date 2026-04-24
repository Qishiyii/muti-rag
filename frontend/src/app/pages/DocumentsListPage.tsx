import { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { Upload, Filter, Search, MoreVertical, FileText, CheckCircle2, Clock, AlertCircle, Sparkles, Cpu, Zap, Database, X } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Badge } from '../components/ui/badge';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '../components/ui/dropdown-menu';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '../components/ui/table';
import { listDocuments, uploadDocument, deleteDocument, type DocumentItem } from '../../api/documents';
import { triggerPipeline } from '../../api/pipeline';

type DocumentStatus = 'created' | 'parsing' | 'parsed' | 'extracting' | 'bridged' | 'indexed' | 'failed';

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function timeAgo(dateStr: string): string {
  const diff = Date.now() - new Date(dateStr).getTime();
  const mins = Math.floor(diff / 60000);
  if (mins < 1) return '刚刚';
  if (mins < 60) return `${mins}分钟前`;
  const hours = Math.floor(mins / 60);
  if (hours < 24) return `${hours}小时前`;
  const days = Math.floor(hours / 24);
  return `${days}天前`;
}

function StatusBadge({ status }: { status: string }) {
  const variants: Record<string, { label: string; gradient: string; borderColor: string; icon: any; animate?: boolean }> = {
    created: { label: '已创建', gradient: 'from-slate-600 to-slate-700', borderColor: 'border-slate-500/50', icon: Clock },
    parsing: { label: '解析中', gradient: 'from-yellow-500 to-orange-500', borderColor: 'border-yellow-400/50', icon: Cpu, animate: true },
    parsed: { label: '已解析', gradient: 'from-blue-500 to-cyan-500', borderColor: 'border-blue-400/50', icon: CheckCircle2 },
    extracting: { label: '抽取中', gradient: 'from-purple-500 to-pink-500', borderColor: 'border-purple-400/50', icon: Zap, animate: true },
    bridging: { label: '桥接中', gradient: 'from-indigo-500 to-blue-500', borderColor: 'border-indigo-400/50', icon: Zap, animate: true },
    bridged: { label: '已桥接', gradient: 'from-indigo-500 to-blue-500', borderColor: 'border-indigo-400/50', icon: CheckCircle2 },
    indexing: { label: '索引中', gradient: 'from-teal-500 to-emerald-500', borderColor: 'border-teal-400/50', icon: Cpu, animate: true },
    indexed: { label: '索引完成', gradient: 'from-green-500 to-emerald-500', borderColor: 'border-green-400/50', icon: CheckCircle2 },
    failed: { label: '失败', gradient: 'from-red-500 to-pink-500', borderColor: 'border-red-400/50', icon: AlertCircle },
  };

  const variant = variants[status] || { label: status, gradient: 'from-gray-500 to-gray-600', borderColor: 'border-gray-400/50', icon: Clock };
  const Icon = variant.icon;

  return (
    <Badge variant="outline" className={`relative bg-gradient-to-r ${variant.gradient} border-2 ${variant.borderColor} px-4 py-2 font-bold text-white shadow-lg overflow-hidden group`}>
      <Icon size={14} className={`mr-2 relative ${variant.animate ? 'animate-spin' : ''}`} />
      <span className="relative">{variant.label}</span>
      {variant.animate && (
        <div className="absolute inset-0 bg-gradient-to-r from-transparent via-white/30 to-transparent -skew-x-12 animate-[shine_2s_infinite]"></div>
      )}
    </Badge>
  );
}

export function DocumentsListPage() {
  const navigate = useNavigate();
  const [docs, setDocs] = useState<DocumentItem[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);
  const [dragActive, setDragActive] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const fileInputRef = useRef<HTMLInputElement>(null);

  const fetchDocs = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await listDocuments({ page_size: 50 });
      setDocs(data.items);
      setTotal(data.total);
    } catch (err: any) {
      setError(err.message || '加载文档列表失败');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDocs();
  }, []);

  const handleUpload = async (file: File) => {
    setUploading(true);
    try {
      const formData = new FormData();
      formData.append('file', file);
      formData.append('language', 'ch');
      formData.append('auto_index', 'true');
      await uploadDocument(formData);
      await fetchDocs();
    } catch (err: any) {
      alert(`上传失败: ${err.message}`);
    } finally {
      setUploading(false);
    }
  };

  const handleDrop = async (e: React.DragEvent) => {
    e.preventDefault();
    setDragActive(false);
    const file = e.dataTransfer.files[0];
    if (file) await handleUpload(file);
  };

  const handleDelete = async (id: string, e: React.MouseEvent) => {
    e.stopPropagation();
    if (!confirm('确定删除此文档？')) return;
    try {
      await deleteDocument(id);
      await fetchDocs();
    } catch (err: any) {
      alert(`删除失败: ${err.message}`);
    }
  };

  const handleReindex = async (id: string, e: React.MouseEvent) => {
    e.stopPropagation();
    try {
      await triggerPipeline(id, { stages: ['parse', 'extract', 'bridge', 'index'], force: true });
      await fetchDocs();
    } catch (err: any) {
      alert(`重新索引失败: ${err.message}`);
    }
  };

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) handleUpload(file);
  };

  const filteredDocs = searchQuery
    ? docs.filter((d) => d.filename.toLowerCase().includes(searchQuery.toLowerCase()))
    : docs;

  return (
    <div className="p-8 min-h-full relative">
      <div className="max-w-7xl mx-auto space-y-8 relative">
        {/* Header */}
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-6">
            <div className="relative">
              <div className="w-20 h-20 rounded-2xl bg-gradient-to-br from-cyan-500 via-blue-500 to-purple-600 flex items-center justify-center shadow-2xl shadow-cyan-500/50">
                <Database size={40} className="text-white" />
                <div className="absolute inset-0 bg-gradient-to-br from-cyan-500 to-purple-600 rounded-2xl blur-xl opacity-50"></div>
              </div>
              <div className="absolute -top-2 -right-2">
                <Sparkles size={20} className="text-yellow-400 animate-pulse" />
              </div>
            </div>
            <div>
              <h1 className="text-5xl font-black bg-gradient-to-r from-cyan-400 via-blue-400 to-purple-400 bg-clip-text text-transparent mb-2">
                文档库
              </h1>
              <p className="text-cyan-300/70 font-mono text-sm">KNOWLEDGE BASE MANAGEMENT SYSTEM</p>
            </div>
          </div>
          <div className="flex gap-3">
            <input
              ref={fileInputRef}
              type="file"
              className="hidden"
              onChange={handleFileSelect}
            />
            <Button
              onClick={() => fileInputRef.current?.click()}
              disabled={uploading}
              className="relative group bg-gradient-to-r from-cyan-500 via-blue-500 to-purple-600 hover:from-cyan-600 hover:via-blue-600 hover:to-purple-700 shadow-2xl shadow-cyan-500/50 hover:shadow-cyan-500/70 transition-all hover:scale-110 text-white font-bold px-8 py-6 text-base border-2 border-cyan-400/30"
            >
              <div className="absolute inset-0 bg-gradient-to-r from-cyan-500 to-purple-600 rounded-lg blur-xl opacity-50 group-hover:opacity-75 transition-opacity"></div>
              <Upload size={20} className={`mr-2 relative ${uploading ? 'animate-spin' : ''}`} />
              <span className="relative">{uploading ? '上传中...' : '上传文档'}</span>
            </Button>
          </div>
        </div>

        {/* Upload Dropzone */}
        <div
          onDragEnter={(e) => { e.preventDefault(); setDragActive(true); }}
          onDragLeave={(e) => { e.preventDefault(); setDragActive(false); }}
          onDragOver={(e) => e.preventDefault()}
          onDrop={handleDrop}
          className={`relative border-2 border-dashed rounded-3xl p-20 text-center transition-all duration-500 overflow-hidden ${
            dragActive
              ? 'border-cyan-400 bg-gradient-to-br from-cyan-500/20 via-blue-500/20 to-purple-500/20 shadow-2xl shadow-cyan-500/30 scale-[1.02]'
              : 'border-cyan-500/30 bg-slate-800/50 backdrop-blur-xl hover:border-cyan-400/50 hover:bg-slate-800/70'
          }`}
        >
          <div className="absolute inset-0 opacity-10">
            <div className="absolute inset-0" style={{
              backgroundImage: 'linear-gradient(cyan 1px, transparent 1px), linear-gradient(90deg, cyan 1px, transparent 1px)',
              backgroundSize: '50px 50px'
            }}></div>
          </div>
          <div className={`relative inline-flex p-8 rounded-3xl mb-6 transition-all duration-500 ${
            dragActive
              ? 'bg-gradient-to-br from-cyan-500 to-blue-600 shadow-2xl shadow-cyan-500/50 scale-110'
              : 'bg-gradient-to-br from-slate-700 to-slate-800 border-2 border-cyan-500/20'
          }`}>
            <FileText size={64} className={dragActive ? 'text-white animate-pulse' : 'text-cyan-400'} />
          </div>
          <p className="relative text-2xl font-black mb-3 bg-gradient-to-r from-cyan-400 to-blue-400 bg-clip-text text-transparent">
            拖拽文件到此处上传
          </p>
          <p className="relative text-sm text-cyan-300/60 font-mono mb-6">
            支持 PDF、DOCx、PPT、HTML、图片格式，单文件最大 200MB
          </p>
        </div>

        {/* Search */}
        <div className="flex items-center gap-4">
          <div className="flex-1">
            <div className="relative group">
              <Search size={20} className="absolute left-5 top-1/2 -translate-y-1/2 text-cyan-400 group-hover:text-cyan-300 transition-colors" />
              <Input
                placeholder="搜索文档..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="pl-14 h-14 bg-slate-800/50 backdrop-blur-xl border-2 border-cyan-500/30 focus:border-cyan-400 focus:ring-4 focus:ring-cyan-500/20 rounded-2xl shadow-lg text-cyan-100 placeholder:text-cyan-400/40 font-mono"
              />
            </div>
          </div>
          <div className="text-sm text-cyan-400/60 font-mono">
            共 {total} 个文档
          </div>
        </div>

        {/* Content */}
        {loading ? (
          <div className="text-center py-20">
            <div className="inline-flex p-6 rounded-3xl bg-slate-800/50 backdrop-blur-xl border-2 border-cyan-500/30">
              <Cpu size={48} className="text-cyan-400 animate-spin" />
            </div>
            <p className="mt-6 text-lg font-bold text-cyan-400">加载中...</p>
          </div>
        ) : error ? (
          <div className="text-center py-20">
            <div className="inline-flex p-6 rounded-3xl bg-slate-800/50 backdrop-blur-xl border-2 border-red-500/30">
              <AlertCircle size={48} className="text-red-400" />
            </div>
            <p className="mt-6 text-lg font-bold text-red-400">{error}</p>
            <Button onClick={fetchDocs} className="mt-4 bg-gradient-to-r from-cyan-500 to-blue-600 text-white font-bold px-8 py-3 rounded-2xl">
              重试
            </Button>
          </div>
        ) : filteredDocs.length === 0 ? (
          <div className="text-center py-20">
            <div className="inline-flex p-6 rounded-3xl bg-slate-800/50 backdrop-blur-xl border-2 border-cyan-500/30">
              <FileText size={48} className="text-cyan-400/50" />
            </div>
            <p className="mt-6 text-lg font-bold text-cyan-400/70">
              {searchQuery ? '没有匹配的文档' : '暂无文档，拖拽或点击上传'}
            </p>
          </div>
        ) : (
          <div className="relative bg-slate-800/50 backdrop-blur-xl rounded-3xl border-2 border-cyan-500/20 shadow-2xl overflow-hidden">
            <div className="absolute top-0 left-0 right-0 h-px bg-gradient-to-r from-transparent via-cyan-400 to-transparent"></div>
            <Table>
              <TableHeader>
                <TableRow className="border-b border-cyan-500/20 hover:bg-slate-700/30">
                  <TableHead className="font-bold text-cyan-400 text-sm uppercase tracking-wider">文件名</TableHead>
                  <TableHead className="font-bold text-cyan-400 text-sm uppercase tracking-wider">状态</TableHead>
                  <TableHead className="font-bold text-cyan-400 text-sm uppercase tracking-wider">页数</TableHead>
                  <TableHead className="font-bold text-cyan-400 text-sm uppercase tracking-wider">大小</TableHead>
                  <TableHead className="font-bold text-cyan-400 text-sm uppercase tracking-wider">上传时间</TableHead>
                  <TableHead className="w-12"></TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {filteredDocs.map((doc) => (
                  <TableRow
                    key={doc.document_id}
                    className="group cursor-pointer hover:bg-gradient-to-r hover:from-cyan-500/10 hover:to-blue-500/10 transition-all border-b border-cyan-500/10 last:border-0 relative"
                    onClick={() => navigate(`/documents/${doc.document_id}`)}
                  >
                    <div className="absolute left-0 top-0 bottom-0 w-1 bg-gradient-to-b from-cyan-400 to-blue-500 opacity-0 group-hover:opacity-100 transition-opacity"></div>
                    <TableCell className="font-bold text-cyan-100 group-hover:text-cyan-300 transition-colors pl-6">
                      <div className="flex items-center gap-3">
                        <div className="w-10 h-10 rounded-lg bg-gradient-to-br from-cyan-500/20 to-blue-500/20 flex items-center justify-center border border-cyan-500/30">
                          <FileText size={18} className="text-cyan-400" />
                        </div>
                        {doc.filename}
                      </div>
                    </TableCell>
                    <TableCell>
                      <StatusBadge status={doc.status} />
                    </TableCell>
                    <TableCell className="text-cyan-300/80 font-mono">{doc.page_count || '-'}</TableCell>
                    <TableCell className="text-cyan-300/80 font-mono">{formatBytes(doc.size_bytes)}</TableCell>
                    <TableCell className="text-cyan-400/60 font-mono text-xs">{timeAgo(doc.created_at)}</TableCell>
                    <TableCell>
                      <DropdownMenu>
                        <DropdownMenuTrigger asChild onClick={(e) => e.stopPropagation()}>
                          <Button variant="ghost" size="icon" className="hover:bg-cyan-500/20 rounded-xl border border-cyan-500/0 hover:border-cyan-500/30 transition-all">
                            <MoreVertical size={16} className="text-cyan-400" />
                          </Button>
                        </DropdownMenuTrigger>
                        <DropdownMenuContent align="end" className="rounded-2xl shadow-2xl bg-slate-800 border-2 border-cyan-500/30 backdrop-blur-xl">
                          <DropdownMenuItem className="rounded-xl text-cyan-300 hover:bg-cyan-500/20 font-semibold"
                            onClick={(e) => { e.stopPropagation(); navigate(`/documents/${doc.document_id}`); }}>
                            打开
                          </DropdownMenuItem>
                          <DropdownMenuItem className="rounded-xl text-cyan-300 hover:bg-cyan-500/20 font-semibold"
                            onClick={(e) => handleReindex(doc.document_id, e)}>
                            重新索引
                          </DropdownMenuItem>
                          <DropdownMenuItem className="text-red-400 rounded-xl hover:bg-red-500/20 font-semibold"
                            onClick={(e) => handleDelete(doc.document_id, e)}>
                            删除
                          </DropdownMenuItem>
                        </DropdownMenuContent>
                      </DropdownMenu>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>
        )}
      </div>
    </div>
  );
}
