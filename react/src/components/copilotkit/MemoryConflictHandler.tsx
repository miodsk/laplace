import {useHumanInTheLoop, ToolCallStatus} from "@copilotkit/react-core/v2";
import {z} from "zod";
import {Card, CardContent} from "@/components/ui/card";
import {Button} from "@/components/ui/button";
import {AlertTriangle} from "lucide-react";

export function MemoryConflictHandler() {
    useHumanInTheLoop(
        {
            name: "confirmMemoryUpdate",
            description: "当检测到已有记忆与新信息冲突时，请求用户确认是否更新记忆。只有在 search_memory 发现同类记忆时才调用。",
            parameters: z.object({
                oldContent: z.string().describe("已有记忆的内容"),
                newContent: z.string().describe("用户提供的新信息"),
            }),
            render: ({args, status, respond}) => {
                if (status === ToolCallStatus.InProgress) {
                    return <div className="text-sm text-muted-foreground">检测记忆冲突...</div>;
                }

                if (status === ToolCallStatus.Executing && respond) {
                    return (
                        <Card size="sm">
                            <CardContent className="p-3 space-y-2">
                                <div className="flex items-center gap-2 text-sm font-medium">
                                    <AlertTriangle className="h-4 w-4 text-yellow-500"/>
                                    记忆冲突
                                </div>
                                <div className="text-xs text-muted-foreground space-y-1">
                                    <p><span className="font-medium text-foreground">已有记忆：</span>{args.oldContent}</p>
                                    <p><span className="font-medium text-foreground">新信息：</span>{args.newContent}</p>
                                </div>
                                <div className="flex gap-2 pt-1">
                                    <Button size="sm" onClick={() => respond({action: "update"})}>
                                        更新为新记忆
                                    </Button>
                                    <Button size="sm" variant="outline" onClick={() => respond({action: "keep"})}>
                                        保留旧记忆
                                    </Button>
                                </div>
                            </CardContent>
                        </Card>
                    );
                }

                if (status === ToolCallStatus.Complete) {
                    return <div className="text-xs text-muted-foreground">记忆冲突已处理</div>;
                }

                return null;
            },
        },
        [],
    );

    return null;
}
