import {Card, CardContent, CardDescription, CardHeader, CardTitle} from "@/components/ui/card"
import {Badge} from "@/components/ui/badge"
import {Button} from "@/components/ui/button"
import {BookOpen, Plus, Eye} from "lucide-react"
import {useEffect, useState} from "react"

interface Skill {
    name: string
    description: string
}

export default function Skill() {
    const [skills, setSkills] = useState<Skill[]>([])
    const [selected, setSelected] = useState<string | null>(null)
    const [content, setContent] = useState('')

    useEffect(() => {
        fetch('http://localhost:8000/agent/skills')
            .then(res => res.json())
            .then(data => setSkills(data.skills || []))
            .catch(() => setSkills([]))
    }, [])

    const loadSkill = async (name: string) => {
        const res = await fetch(`http://localhost:8000/agent/skills/${name}`)
        const data = await res.json()
        setSelected(name)
        setContent(data.content || '')
    }

    return (
        <div className="space-y-6">
            <div className="flex items-center justify-between">
                <div>
                    <h1 className="text-2xl font-bold">Skills</h1>
                    <p className="text-muted-foreground">管理 Agent 技能文件</p>
                </div>
                <Button>
                    <Plus className="h-4 w-4 mr-2"/>
                    添加技能
                </Button>
            </div>

            {skills.length === 0 ? (
                <Card>
                    <CardContent className="p-8 text-center text-muted-foreground">
                        <BookOpen className="h-10 w-10 mx-auto mb-2 opacity-50"/>
                        <p>暂无技能</p>
                        <p className="text-sm">在 skills 目录添加 .md 文件</p>
                    </CardContent>
                </Card>
            ) : (
                <div className="grid gap-4 md:grid-cols-2">
                    {skills.map((skill) => (
                        <Card key={skill.name} className="cursor-pointer hover:bg-accent transition-colors"
                              onClick={() => loadSkill(skill.name)}>
                            <CardHeader className="pb-2">
                                <div className="flex items-center justify-between">
                                    <div className="flex items-center gap-2">
                                        <BookOpen className="h-5 w-5 text-muted-foreground"/>
                                        <CardTitle className="text-base">{skill.description}</CardTitle>
                                    </div>
                                    <Badge variant="secondary">{skill.name}</Badge>
                                </div>
                                <CardDescription>
                                    {skill.name}.md
                                </CardDescription>
                            </CardHeader>
                            <CardContent>
                                <div className="flex items-center justify-end">
                                    <Button variant="ghost" size="sm">
                                        <Eye className="h-4 w-4 mr-1"/>
                                        查看
                                    </Button>
                                </div>
                            </CardContent>
                        </Card>
                    ))}
                </div>
            )}

            {selected && content && (
                <Card>
                    <CardHeader>
                        <div className="flex items-center justify-between">
                            <CardTitle>{selected}.md</CardTitle>
                            <Button variant="ghost" size="sm" onClick={() => {setSelected(null); setContent('')}}>
                                关闭
                            </Button>
                        </div>
                    </CardHeader>
                    <CardContent>
                        <pre className="text-sm whitespace-pre-wrap bg-muted p-4 rounded-md overflow-auto max-h-96">
                            {content}
                        </pre>
                    </CardContent>
                </Card>
            )}
        </div>
    )
}
