import {Card, CardContent, CardHeader, CardTitle} from "@/components/ui/card"
import {Badge} from "@/components/ui/badge"
import {Button} from "@/components/ui/button"
import {BookMarked, Search, Trash2, RefreshCw, Plus, X} from "lucide-react"
import {useEffect, useState} from "react"

interface KnowledgeAsset {
    id: string
    title: string
    content: string
    tags: string[]
    created_at: string | null
}

export default function Knowledge() {
    const [assets, setAssets] = useState<KnowledgeAsset[]>([])
    const [query, setQuery] = useState('')
    const [loading, setLoading] = useState(false)
    const [showForm, setShowForm] = useState(false)
    const [form, setForm] = useState({title: '', content: '', tags: ''})
    const [expandedId, setExpandedId] = useState<string | null>(null)

    const API = 'http://localhost:8000'

    const fetchAssets = async () => {
        setLoading(true)
        try {
            const res = await fetch(`${API}/knowledge`)
            const data = await res.json()
            setAssets(data.assets || [])
        } catch {
            setAssets([])
        }
        setLoading(false)
    }

    const searchAssets = async () => {
        if (!query.trim()) return fetchAssets()
        setLoading(true)
        try {
            const res = await fetch(`${API}/knowledge/search?q=${encodeURIComponent(query)}`)
            const data = await res.json()
            setAssets(data.results || [])
        } catch {
            setAssets([])
        }
        setLoading(false)
    }

    const createAsset = async () => {
        if (!form.title.trim() || !form.content.trim()) return
        try {
            const tags = form.tags.split(',').map(t => t.trim()).filter(Boolean)
            await fetch(`${API}/knowledge`, {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({title: form.title, content: form.content, tags}),
            })
            setForm({title: '', content: '', tags: ''})
            setShowForm(false)
            fetchAssets()
        } catch { /* empty */ }
    }

    const deleteAsset = async (id: string) => {
        try {
            await fetch(`${API}/knowledge/${id}`, {method: 'DELETE'})
            setAssets(prev => prev.filter(a => a.id !== id))
        } catch { /* empty */ }
    }

    useEffect(() => {
        let cancelled = false
        const load = async () => {
            setLoading(true)
            try {
                const res = await fetch(`${API}/knowledge`)
                const data = await res.json()
                if (!cancelled) setAssets(data.assets || [])
            } catch {
                if (!cancelled) setAssets([])
            }
            if (!cancelled) setLoading(false)
        }
        load()
        return () => { cancelled = true }
    }, []) // eslint-disable-line react-hooks/exhaustive-deps

    return (
        <div className="space-y-6">
            {/* Header */}
            <div className="flex items-center justify-between">
                <div>
                    <h1 className="text-2xl font-bold">Knowledge</h1>
                    <p className="text-muted-foreground">管理知识资产，Agent 可检索并引用</p>
                </div>
                <div className="flex gap-2">
                    <div className="flex items-center gap-2">
                        <input
                            className="h-8 w-48 rounded-md border bg-transparent px-3 text-sm"
                            placeholder="搜索知识资产..."
                            value={query}
                            onChange={(e) => setQuery(e.target.value)}
                            onKeyDown={(e) => e.key === 'Enter' && searchAssets()}
                        />
                        <Button variant="outline" size="sm" onClick={searchAssets}>
                            <Search className="h-4 w-4"/>
                        </Button>
                    </div>
                    <Button variant="outline" size="sm" onClick={fetchAssets}>
                        <RefreshCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`}/>
                    </Button>
                    <Button size="sm" onClick={() => setShowForm(!showForm)}>
                        {showForm ? <X className="h-4 w-4 mr-1"/> : <Plus className="h-4 w-4 mr-1"/>}
                        {showForm ? '取消' : '新增'}
                    </Button>
                </div>
            </div>

            {/* Add Form */}
            {showForm && (
                <Card>
                    <CardHeader>
                        <CardTitle>新增知识资产</CardTitle>
                    </CardHeader>
                    <CardContent className="space-y-3">
                        <input
                            className="w-full h-9 rounded-md border bg-transparent px-3 text-sm"
                            placeholder="标题"
                            value={form.title}
                            onChange={(e) => setForm({...form, title: e.target.value})}
                        />
                        <textarea
                            className="w-full min-h-[120px] rounded-md border bg-transparent px-3 py-2 text-sm resize-y"
                            placeholder="内容"
                            value={form.content}
                            onChange={(e) => setForm({...form, content: e.target.value})}
                        />
                        <input
                            className="w-full h-9 rounded-md border bg-transparent px-3 text-sm"
                            placeholder="标签（逗号分隔）"
                            value={form.tags}
                            onChange={(e) => setForm({...form, tags: e.target.value})}
                        />
                        <Button onClick={createAsset}>提交</Button>
                    </CardContent>
                </Card>
            )}

            {/* Asset List */}
            {assets.length === 0 ? (
                <Card>
                    <CardContent className="p-8 text-center text-muted-foreground">
                        <BookMarked className="h-10 w-10 mx-auto mb-2 opacity-50"/>
                        <p>暂无知识资产</p>
                        <p className="text-sm">点击「新增」添加第一份知识资产</p>
                    </CardContent>
                </Card>
            ) : (
                <div className="grid gap-3">
                    {assets.map((asset) => (
                        <Card key={asset.id} className="cursor-pointer" onClick={() => setExpandedId(expandedId === asset.id ? null : asset.id)}>
                            <CardContent className="p-4">
                                <div className="flex items-start justify-between">
                                    <div className="flex-1 min-w-0">
                                        <div className="flex items-center gap-2 mb-1">
                                            <BookMarked className="h-4 w-4 text-muted-foreground shrink-0"/>
                                            <span className="font-medium truncate">{asset.title}</span>
                                            {asset.tags?.map((tag) => (
                                                <Badge key={tag} variant="secondary" className="text-xs">{tag}</Badge>
                                            ))}
                                        </div>
                                        {expandedId === asset.id ? (
                                            <p className="text-sm text-muted-foreground mt-2 whitespace-pre-wrap">{asset.content}</p>
                                        ) : (
                                            <p className="text-sm text-muted-foreground truncate">{asset.content.slice(0, 100)}</p>
                                        )}
                                        {asset.created_at && (
                                            <span className="text-xs text-muted-foreground mt-1 block">
                                                {new Date(asset.created_at).toLocaleString()}
                                            </span>
                                        )}
                                    </div>
                                    <Button
                                        variant="ghost"
                                        size="icon"
                                        className="h-7 w-7 shrink-0 ml-2"
                                        onClick={(e) => {
                                            e.stopPropagation()
                                            deleteAsset(asset.id)
                                        }}
                                    >
                                        <Trash2 className="h-3.5 w-3.5 text-destructive"/>
                                    </Button>
                                </div>
                            </CardContent>
                        </Card>
                    ))}
                </div>
            )}
        </div>
    )
}
