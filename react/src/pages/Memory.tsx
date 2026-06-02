import {Card, CardContent} from "@/components/ui/card"
import {Badge} from "@/components/ui/badge"
import {Button} from "@/components/ui/button"
import {Brain, Search, Trash2, RefreshCw} from "lucide-react"
import {useEffect, useState} from "react"

interface Memory {
    id: string
    content: string
    created_at: string | null
}

export default function Memory() {
    const [memories, setMemories] = useState<Memory[]>([])
    const [query, setQuery] = useState('')
    const [loading, setLoading] = useState(false)

    const fetchMemories = async () => {
        setLoading(true)
        try {
            const res = await fetch('http://localhost:8000/agent/memories')
            const data = await res.json()
            setMemories(data.memories || [])
        } catch {
            setMemories([])
        }
        setLoading(false)
    }

    const searchMemories = async () => {
        if (!query.trim()) return fetchMemories()
        setLoading(true)
        try {
            const res = await fetch(`http://localhost:8000/agent/memories/search?q=${encodeURIComponent(query)}`)
            const data = await res.json()
            setMemories(data.memories || [])
        } catch {
            setMemories([])
        }
        setLoading(false)
    }

    useEffect(() => {
        fetchMemories()
    }, [])

    return (
        <div className="space-y-6">
            <div className="flex items-center justify-between">
                <div>
                    <h1 className="text-2xl font-bold">Memory</h1>
                    <p className="text-muted-foreground">管理 Agent 长期记忆</p>
                </div>
                <div className="flex gap-2">
                    <div className="flex items-center gap-2">
                        <input
                            className="h-9 w-48 rounded-md border bg-transparent px-3 text-sm"
                            placeholder="搜索记忆..."
                            value={query}
                            onChange={(e) => setQuery(e.target.value)}
                            onKeyDown={(e) => e.key === 'Enter' && searchMemories()}
                        />
                        <Button variant="outline" size="sm" onClick={searchMemories}>
                            <Search className="h-4 w-4"/>
                        </Button>
                    </div>
                    <Button variant="outline" size="sm" onClick={fetchMemories}>
                        <RefreshCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`}/>
                    </Button>
                </div>
            </div>

            {memories.length === 0 ? (
                <Card>
                    <CardContent className="p-8 text-center text-muted-foreground">
                        <Brain className="h-10 w-10 mx-auto mb-2 opacity-50"/>
                        <p>暂无记忆</p>
                        <p className="text-sm">对话中提到的个人信息会被自动保存</p>
                    </CardContent>
                </Card>
            ) : (
                <div className="grid gap-3">
                    {memories.map((memory) => (
                        <Card key={memory.id}>
                            <CardContent className="p-4">
                                <div className="flex items-start justify-between">
                                    <div className="flex items-start gap-3">
                                        <Brain className="h-5 w-5 text-muted-foreground mt-0.5"/>
                                        <div>
                                            <p className="text-sm">{memory.content}</p>
                                            {memory.created_at && (
                                                <span className="text-xs text-muted-foreground">
                                                    {new Date(memory.created_at).toLocaleString()}
                                                </span>
                                            )}
                                        </div>
                                    </div>
                                    <Button variant="ghost" size="icon">
                                        <Trash2 className="h-4 w-4 text-destructive"/>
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
