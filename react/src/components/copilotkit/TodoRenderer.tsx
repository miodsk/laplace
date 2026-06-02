import {CheckCircle2, Circle, Clock, ListTodo} from "lucide-react";
import {Card, CardContent, CardHeader, CardTitle} from "@/components/ui/card";
import {Badge} from "@/components/ui/badge";

interface TodoItem {
    id?: string;
    content: string;
    status?: string;
}

interface TodoListProps {
    todos: TodoItem[];
}

interface TodoUpdateProps {
    todo_id: string;
    status: "pending" | "in_progress" | "completed";
}

const statusConfig = {
    pending: {icon: Circle, label: "待处理", variant: "secondary" as const},
    in_progress: {icon: Clock, label: "进行中", variant: "default" as const},
    completed: {icon: CheckCircle2, label: "已完成", variant: "success" as const},
};

export function TodoList({todos}: TodoListProps) {
    return (
        <Card className="w-full">
            <CardHeader className="pb-2">
                <CardTitle className="flex items-center gap-2 text-sm">
                    <ListTodo className="h-4 w-4"/>
                    任务列表
                </CardTitle>
            </CardHeader>
            <CardContent className="space-y-2">
                {todos.map((todo, i) => {
                    const config = statusConfig[todo.status || "pending"];
                    const Icon = config.icon;
                    return (
                        <div key={todo.id || i} className="flex items-center gap-2">
                            <Icon className="h-4 w-4 text-muted-foreground"/>
                            <span className="flex-1 text-sm">{todo.content}</span>
                            <Badge variant={config.variant} className="text-xs">
                                {config.label}
                            </Badge>
                        </div>
                    );
                })}
            </CardContent>
        </Card>
    );
}

export function TodoUpdate({todo_id, status}: TodoUpdateProps) {
    const config = statusConfig[status];
    const Icon = config.icon;
    return (
        <div className="flex items-center gap-2">
            <Icon className="h-4 w-4 text-muted-foreground"/>
            <span className="text-sm">任务 {todo_id}</span>
            <Badge variant={config.variant} className="text-xs">
                {config.label}
            </Badge>
        </div>
    );
}
