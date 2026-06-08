import {Card, CardContent, CardHeader, CardTitle} from "@/components/ui/card"
import {Badge} from "@/components/ui/badge"
import {Button} from "@/components/ui/button"
import {FileText, Upload, Trash2, RefreshCw, Folder, FolderPlus, Plus, X} from "lucide-react"
import {useEffect, useState, useRef} from "react"

interface DocumentItem {
    id: string
    filename: string
    collection: string
    chunks: number
    created_at: string | null
}

export default function Documents() {
    const [documents, setDocuments] = useState<DocumentItem[]>([])
    const [loading, setLoading] = useState(false)
    const [uploading, setUploading] = useState(false)
    const [collections, setCollections] = useState<string[]>([])
    const [activeCollection, setActiveCollection] = useState<string>('')
    const [selectedCollection, setSelectedCollection] = useState('knowledge_assets')
    const [newCollection, setNewCollection] = useState('')
    const [showNewCollection, setShowNewCollection] = useState(false)
    const fileInputRef = useRef<HTMLInputElement>(null)

    const API = 'http://localhost:8000'

    const fetchCollections = async () => {
        try {
            const res = await fetch(`${API}/knowledge/collections`)
            const data = await res.json()
            setCollections(data.collections || [])
        } catch { /* empty */ }
    }

    const fetchDocuments = async () => {
        setLoading(true)
        try {
            const url = activeCollection
                ? `${API}/documents?collection=${encodeURIComponent(activeCollection)}`
                : `${API}/documents`
            const res = await fetch(url)
            const data = await res.json()
            setDocuments(data.documents || [])
        } catch {
            setDocuments([])
        }
        setLoading(false)
    }

    const createCollection = async () => {
        const name = newCollection.trim()
        if (!name) return
        try {
            await fetch(`${API}/knowledge/collections`, {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({name}),
            })
            setNewCollection('')
            setShowNewCollection(false)
            fetchCollections()
        } catch { /* empty */ }
    }

    const uploadFile = async (e: React.ChangeEvent<HTMLInputElement>) => {
        const file = e.target.files?.[0]
        if (!file) return
        setUploading(true)
        try {
            const fd = new FormData()
            fd.append('file', file)
            fd.append('collection', selectedCollection)
            const res = await fetch(`${API}/documents/upload`, {method: 'POST', body: fd})
            const data = await res.json()
            if (res.ok) {
                fetchDocuments()
                fetchCollections()
            }
        } catch { /* empty */ }
        setUploading(false)
        if (fileInputRef.current) fileInputRef.current.value = ''
    }

    const deleteDocument = async (id: string) => {
        try {
            await fetch(`${API}/documents/${id}`, {method: 'DELETE'})
            setDocuments(prev => prev.filter(d => d.id !== id))
        } catch { /* empty */ }
    }

    useEffect(() => {
        fetchCollections()
    }, [])

    useEffect(() => {
        fetchDocuments()
    }, [activeCollection])

    return (
        <div className="space-y-6">
            {/* Header */}
            <div className="flex items-center justify-between">
                <div>
                    <h1 className="text-2xl font-bold">Documents</h1>
                    <p className="text-muted-foreground">上传文档，自动切片并存入向量库</p>
                </div>
                <div className="flex gap-2">
                    <Button variant="outline" size="sm" onClick={fetchDocuments}>
                        <RefreshCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`}/>
                    </Button>
                </div>
            </div>

            {/* Collection Filter */}
            <div className="flex items-center gap-2 flex-wrap">
                <span className="text-sm text-muted-foreground">Collection:</span>
                <Badge
                    variant={activeCollection === '' ? 'default' : 'outline'}
                    className="cursor-pointer"
                    onClick={() => setActiveCollection('')}
                >
                    全部
                </Badge>
                {collections.map(c => (
                    <Badge
                        key={c}
                        variant={activeCollection === c ? 'default' : 'outline'}
                        className="cursor-pointer"
                        onClick={() => setActiveCollection(c)}
                    >
                        <Folder className="h-3 w-3 mr-1"/>
                        {c}
                    </Badge>
                ))}
                {showNewCollection ? (
                    <div className="flex items-center gap-1">
                        <input
                            className="h-6 w-32 rounded border bg-transparent px-2 text-xs"
                            placeholder="新 collection 名称"
                            value={newCollection}
                            onChange={(e) => setNewCollection(e.target.value)}
                            onKeyDown={(e) => e.key === 'Enter' && createCollection()}
                            autoFocus
                        />
                        <Button variant="ghost" size="icon" className="h-6 w-6" onClick={createCollection}>
                            <Plus className="h-3 w-3"/>
                        </Button>
                        <Button variant="ghost" size="icon" className="h-6 w-6" onClick={() => setShowNewCollection(false)}>
                            <X className="h-3 w-3"/>
                        </Button>
                    </div>
                ) : (
                    <Badge
                        variant="outline"
                        className="cursor-pointer text-muted-foreground"
                        onClick={() => setShowNewCollection(true)}
                    >
                        <FolderPlus className="h-3 w-3 mr-1"/>
                        新增
                    </Badge>
                )}
            </div>

            {/* Upload */}
            <Card>
                <CardHeader>
                    <CardTitle className="text-base">上传文档</CardTitle>
                </CardHeader>
                <CardContent className="space-y-3">
                    <div className="flex items-center gap-3">
                        <select
                            className="h-9 rounded-md border bg-transparent px-3 text-sm"
                            value={selectedCollection}
                            onChange={(e) => setSelectedCollection(e.target.value)}
                        >
                            {collections.map(c => (
                                <option key={c} value={c}>{c}</option>
                            ))}
                        </select>
                        <div className="relative">
                            <input
                                ref={fileInputRef}
                                type="file"
                                accept=".pdf,.md,.txt,.docx"
                                className="absolute inset-0 opacity-0 cursor-pointer"
                                onChange={uploadFile}
                            />
                            <Button disabled={uploading}>
                                <Upload className="h-4 w-4 mr-1"/>
                                {uploading ? '上传中...' : '选择文件'}
                            </Button>
                        </div>
                    </div>
                    <p className="text-xs text-muted-foreground">支持 PDF、Markdown、TXT、DOCX，自动切片存入所选 Collection</p>
                </CardContent>
            </Card>

            {/* Document List */}
            {documents.length === 0 ? (
                <Card>
                    <CardContent className="p-8 text-center text-muted-foreground">
                        <FileText className="h-10 w-10 mx-auto mb-2 opacity-50"/>
                        <p>暂无文档</p>
                        <p className="text-sm">上传文件后自动切片存入向量库</p>
                    </CardContent>
                </Card>
            ) : (
                <div className="grid gap-3">
                    {documents.map((doc) => (
                        <Card key={doc.id}>
                            <CardContent className="p-4">
                                <div className="flex items-center justify-between">
                                    <div className="flex items-center gap-3 min-w-0">
                                        <FileText className="h-4 w-4 text-muted-foreground shrink-0"/>
                                        <div className="min-w-0">
                                            <div className="flex items-center gap-2">
                                                <span className="text-sm font-medium truncate">{doc.filename}</span>
                                                <Badge variant="outline" className="text-xs shrink-0">{doc.collection}</Badge>
                                                <Badge variant="secondary" className="text-xs shrink-0">{doc.chunks} chunks</Badge>
                                            </div>
                                            {doc.created_at && (
                                                <span className="text-xs text-muted-foreground">
                                                    {new Date(doc.created_at).toLocaleString()}
                                                </span>
                                            )}
                                        </div>
                                    </div>
                                    <Button
                                        variant="ghost"
                                        size="icon"
                                        className="h-7 w-7 shrink-0"
                                        onClick={() => deleteDocument(doc.id)}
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
