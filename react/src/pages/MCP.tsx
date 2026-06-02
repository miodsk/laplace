import {Card, CardContent, CardDescription, CardHeader, CardTitle} from "@/components/ui/card"
import {Badge} from "@/components/ui/badge"
import {Button} from "@/components/ui/button"
import {Server, Plus, Settings, Trash2} from "lucide-react"
import {useEffect, useState} from "react"

interface MCPServer {
    name: string
    transport: string
    command?: string
    url?: string
    args?: string[]
}

export default function MCP() {
    const [servers, setServers] = useState<Record<string, MCPServer>>({})

    useEffect(() => {
        fetch('http://localhost:8000/agent/mcp')
            .then(res => res.json())
            .then(data => setServers(data.servers || {}))
            .catch(() => setServers({}))
    }, [])

    const entries = Object.entries(servers)

    return (
        <div className="space-y-6">
            <div className="flex items-center justify-between">
                <div>
                    <h1 className="text-2xl font-bold">MCP Servers</h1>
                    <p className="text-muted-foreground">管理 Model Context Protocol 服务器</p>
                </div>
                <Button>
                    <Plus className="h-4 w-4 mr-2"/>
                    添加服务器
                </Button>
            </div>

            {entries.length === 0 ? (
                <Card>
                    <CardContent className="p-8 text-center text-muted-foreground">
                        <Server className="h-10 w-10 mx-auto mb-2 opacity-50"/>
                        <p>暂无 MCP Server</p>
                        <p className="text-sm">编辑 mcp.json 配置文件添加</p>
                    </CardContent>
                </Card>
            ) : (
                <div className="grid gap-4">
                    {entries.map(([name, server]) => (
                        <Card key={name}>
                            <CardHeader className="pb-2">
                                <div className="flex items-center justify-between">
                                    <div className="flex items-center gap-2">
                                        <Server className="h-5 w-5 text-muted-foreground"/>
                                        <CardTitle className="text-lg">{name}</CardTitle>
                                        <Badge variant="default">active</Badge>
                                    </div>
                                    <div className="flex gap-2">
                                        <Button variant="outline" size="icon">
                                            <Settings className="h-4 w-4"/>
                                        </Button>
                                        <Button variant="outline" size="icon">
                                            <Trash2 className="h-4 w-4 text-destructive"/>
                                        </Button>
                                    </div>
                                </div>
                                <CardDescription>
                                    Transport: {server.transport}
                                </CardDescription>
                            </CardHeader>
                            <CardContent>
                                <div className="text-sm text-muted-foreground">
                                    <code className="bg-muted px-2 py-1 rounded">
                                        {server.command || server.url} {server.args?.join(" ") || ""}
                                    </code>
                                </div>
                            </CardContent>
                        </Card>
                    ))}
                </div>
            )}
        </div>
    )
}
