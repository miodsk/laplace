import {Badge} from "@/components/ui/badge"
import {Card, CardContent} from "@/components/ui/card"
import {BookMarked, Sparkles, Search, X} from "lucide-react"
import {useState} from "react"

interface SearchResult {
    assetId: string
    title: string
    content: string
    source: string
    score?: number
}

interface KnowledgeSearchResultsProps {
    results: SearchResult[]
}

export function KnowledgeSearchResults({results}: KnowledgeSearchResultsProps) {
    const [selected, setSelected] = useState<SearchResult | null>(null)

    if (!results || results.length === 0) {
        return (
            <div className="text-sm text-muted-foreground py-2">
                未找到相关知识资产
            </div>
        )
    }

    return (
        <>
            <div className="space-y-2">
                <div className="text-xs text-muted-foreground flex items-center gap-1">
                    <Search className="h-3 w-3"/>
                    检索到 {results.length} 条相关知识
                </div>
                {results.map((r, i) => {
                    const isSemantic = r.source === "semantic"
                    return (
                        <Card
                            key={r.assetId || i}
                            size="sm"
                            className="cursor-pointer hover:bg-accent transition-colors"
                            onClick={() => setSelected(r)}
                        >
                            <CardContent className="p-3 space-y-1.5">
                                <div className="flex items-center gap-2">
                                    <BookMarked className="h-3.5 w-3.5 text-muted-foreground shrink-0"/>
                                    <span className="text-sm font-medium truncate">{r.title || "未知"}</span>
                                    <Badge variant={isSemantic ? "default" : "secondary"} className="text-xs gap-1">
                                        {isSemantic ? <Sparkles className="h-2.5 w-2.5"/> : <Search className="h-2.5 w-2.5"/>}
                                        {isSemantic ? "语义" : "关键词"}
                                    </Badge>
                                    {r.score != null && (
                                        <Badge variant="outline" className="text-xs">
                                            {(r.score * 100).toFixed(1)}%
                                        </Badge>
                                    )}
                                </div>
                                <p className="text-xs text-muted-foreground line-clamp-3">{r.content?.slice(0, 200)}</p>
                            </CardContent>
                        </Card>
                    )
                })}
            </div>

            {/* Detail Dialog */}
            {selected && (
                <div
                    className="fixed inset-0 z-50 flex items-center justify-center bg-black/50"
                    onClick={() => setSelected(null)}
                >
                    <div
                        className="bg-card rounded-xl shadow-lg w-full max-w-lg mx-4 max-h-[80vh] flex flex-col ring-1 ring-foreground/10"
                        onClick={(e) => e.stopPropagation()}
                    >
                        <div className="flex items-center justify-between p-4 border-b">
                            <div className="flex items-center gap-2 min-w-0">
                                <BookMarked className="h-4 w-4 text-muted-foreground shrink-0"/>
                                <span className="font-medium truncate">{selected.title}</span>
                                <Badge variant={selected.source === "semantic" ? "default" : "secondary"} className="text-xs gap-1 shrink-0">
                                    {selected.source === "semantic" ? "语义" : "关键词"}
                                </Badge>
                                {selected.score != null && (
                                    <Badge variant="outline" className="text-xs shrink-0">
                                        {(selected.score * 100).toFixed(1)}%
                                    </Badge>
                                )}
                            </div>
                            <button
                                className="h-7 w-7 flex items-center justify-center rounded-md hover:bg-muted transition-colors shrink-0"
                                onClick={() => setSelected(null)}
                            >
                                <X className="h-4 w-4"/>
                            </button>
                        </div>
                        <div className="p-4 overflow-y-auto text-sm leading-relaxed whitespace-pre-wrap">
                            {selected.content}
                        </div>
                    </div>
                </div>
            )}
        </>
    )
}
