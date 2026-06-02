import {useUserStore} from '../store/userStore'
import {Button} from '@/components/ui/button'
import {Card, CardContent} from '@/components/ui/card'
import {Badge} from '@/components/ui/badge'
import {MessageSquare, Trash2, Plus, Pencil, Check} from 'lucide-react'
import {useNavigate} from 'react-router'
import {useEffect, useState} from 'react'

export default function Thread() {
    const {threadId, threads, setThreadId, fetchThreads, deleteThread, updateThreadTitle} = useUserStore()
    const navigate = useNavigate()
    const [editingId, setEditingId] = useState<string | null>(null)
    const [editTitle, setEditTitle] = useState('')

    useEffect(() => {
        fetchThreads()
    }, [])

    const handleSelect = (id: string | null) => {
        setThreadId(id)
        navigate('/')
    }

    const handleSaveTitle = (id: string) => {
        if (editTitle.trim()) {
            updateThreadTitle(id, editTitle.trim())
        }
        setEditingId(null)
    }

    return (
        <div className="space-y-6">
            <div className="flex items-center justify-between">
                <div>
                    <h1 className="text-2xl font-bold">Threads</h1>
                    <p className="text-muted-foreground">管理对话线程</p>
                </div>
                <Button onClick={() => handleSelect(null)}>
                    <Plus className="h-4 w-4 mr-2"/>
                    新建对话
                </Button>
            </div>

            {threads.length === 0 ? (
                <Card>
                    <CardContent className="p-8 text-center text-muted-foreground">
                        <MessageSquare className="h-10 w-10 mx-auto mb-2 opacity-50"/>
                        <p>暂无对话</p>
                        <p className="text-sm">点击「新建对话」开始</p>
                    </CardContent>
                </Card>
            ) : (
                <div className="grid gap-2">
                    {threads.map((thread) => (
                        <Card
                            key={thread.id}
                            className={`cursor-pointer transition-colors hover:bg-accent ${threadId === thread.id ? 'border-primary' : ''}`}
                            onClick={() => handleSelect(thread.id)}
                        >
                            <CardContent className="p-3 flex items-center justify-between">
                                <div className="flex items-center gap-3 flex-1 min-w-0">
                                    <MessageSquare className="h-4 w-4 text-muted-foreground shrink-0"/>
                                    {editingId === thread.id ? (
                                        <input
                                            className="flex-1 text-sm bg-transparent border-b border-primary outline-none px-1"
                                            value={editTitle}
                                            onChange={(e) => setEditTitle(e.target.value)}
                                            onKeyDown={(e) => e.key === 'Enter' && handleSaveTitle(thread.id)}
                                            onBlur={() => handleSaveTitle(thread.id)}
                                            autoFocus
                                            onClick={(e) => e.stopPropagation()}
                                        />
                                    ) : (
                                        <span className="text-sm truncate">
                                            {thread.title || thread.id}
                                        </span>
                                    )}
                                    {threadId === thread.id && (
                                        <Badge variant="default" className="text-xs shrink-0">当前</Badge>
                                    )}
                                </div>
                                <div className="flex items-center gap-1 shrink-0">
                                    {editingId === thread.id ? (
                                        <Button
                                            variant="ghost"
                                            size="icon"
                                            className="h-7 w-7"
                                            onClick={(e) => {
                                                e.stopPropagation()
                                                handleSaveTitle(thread.id)
                                            }}
                                        >
                                            <Check className="h-3.5 w-3.5"/>
                                        </Button>
                                    ) : (
                                        <Button
                                            variant="ghost"
                                            size="icon"
                                            className="h-7 w-7"
                                            onClick={(e) => {
                                                e.stopPropagation()
                                                setEditingId(thread.id)
                                                setEditTitle(thread.title || '')
                                            }}
                                        >
                                            <Pencil className="h-3.5 w-3.5"/>
                                        </Button>
                                    )}
                                    <Button
                                        variant="ghost"
                                        size="icon"
                                        className="h-7 w-7"
                                        onClick={(e) => {
                                            e.stopPropagation()
                                            deleteThread(thread.id)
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
