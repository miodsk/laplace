import {NavLink, Outlet} from 'react-router'
import {Bot, Home, MessageSquare, Server, BookOpen, Brain, Settings, PanelLeftClose, PanelLeft, BookMarked, FileText} from 'lucide-react'
import {Button} from '@/components/ui/button'
import {useState} from 'react'

const NAV_ITEMS = [
    {to: "/", icon: Home, label: "Home"},
    {to: "/thread", icon: MessageSquare, label: "Thread"},
    {to: "/mcp", icon: Server, label: "MCP"},
    {to: "/live2D", icon: Server, label: "Live2D"},
    {to: "/skill", icon: BookOpen, label: "Skill"},
    {to: "/memory", icon: Brain, label: "Memory"},
    {to: "/knowledge", icon: BookMarked, label: "Knowledge"},
    {to: "/documents", icon: FileText, label: "Documents"},
]

export default function RootLayout() {
    const [collapsed, setCollapsed] = useState(false)

    return (
        <div className="flex h-screen">
            {/* Sidebar */}
            <aside className={`${collapsed ? 'w-14' : 'w-56'} border-r bg-card flex flex-col transition-all duration-200 overflow-hidden`}>
                {/* Header */}
                <div className="p-3 border-b flex items-center justify-between">
                    {!collapsed && (
                        <div className="flex items-center gap-2">
                            <Bot className="h-5 w-5 text-primary"/>
                            <span className="font-bold">Sakiko</span>
                        </div>
                    )}
                    <Button
                        variant="ghost"
                        size="icon"
                        className="h-7 w-7 shrink-0"
                        onClick={() => setCollapsed(!collapsed)}
                    >
                        {collapsed ? <PanelLeft className="h-4 w-4"/> : <PanelLeftClose className="h-4 w-4"/>}
                    </Button>
                </div>

                {/* Navigation */}
                <nav className="flex-1 p-2 space-y-1">
                    {NAV_ITEMS.map(({to, icon: Icon, label}) => (
                        <NavLink
                            key={to}
                            to={to}
                            end={to === "/"}
                            title={collapsed ? label : undefined}
                            className={({isActive}) =>
                                `flex items-center gap-3 px-3 py-2 rounded-md text-sm transition-colors ${
                                    isActive
                                        ? "bg-primary text-primary-foreground"
                                        : "text-muted-foreground hover:bg-accent hover:text-accent-foreground"
                                } ${collapsed ? 'justify-center' : ''}`
                            }
                        >
                            <Icon className="h-4 w-4 shrink-0"/>
                            {!collapsed && <span>{label}</span>}
                        </NavLink>
                    ))}
                </nav>

                {/* Footer */}
                <div className="p-2 border-t">
                    <NavLink
                        to="/settings"
                        title={collapsed ? "设置" : undefined}
                        className={({isActive}) =>
                            `flex items-center gap-3 px-3 py-2 rounded-md text-sm transition-colors ${
                                isActive
                                    ? "bg-primary text-primary-foreground"
                                    : "text-muted-foreground hover:bg-accent hover:text-accent-foreground"
                            } ${collapsed ? 'justify-center' : ''}`
                        }
                    >
                        <Settings className="h-4 w-4 shrink-0"/>
                        {!collapsed && <span>设置</span>}
                    </NavLink>
                </div>
            </aside>

            {/* Main content */}
            <main className="flex-1 overflow-y-auto">
                <div className="p-6">
                    <Outlet/>
                </div>
            </main>
        </div>
    )
}
