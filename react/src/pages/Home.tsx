import {CopilotSidebar, CopilotChat, useFrontendTool, useInterrupt, useRenderTool} from "@copilotkit/react-core/v2";
import {z} from "zod";
import {useRef} from "react";
import {Live2DModel} from "untitled-pixi-live2d-engine/cubism-legacy";
import Live2DViewer from "../components/live2D/Live2DViewer";
import Live2DControls from "../components/live2D/Live2DControls";
import {BashConfirm} from "../components/copilotkit/BashConfirm";
import {TodoList, TodoUpdate} from "../components/copilotkit/TodoRenderer";
import {KnowledgeSearchResults} from "../components/copilotkit/KnowledgeSearchResults";
import {ImageViewer} from "../components/copilotkit/ImageViewer";
import {MemoryConflictHandler} from "../components/copilotkit/MemoryConflictHandler";
import {useUserStore} from "../store/userStore";
import {Card, CardContent} from "@/components/ui/card.tsx";

export default function Home() {
    const modelRef = useRef<Live2DModel | null>(null);
    const {threadId} = useUserStore();

    useInterrupt({
        agentId: "sakiko",
        render: ({event, resolve}) => {
            console.log('event',event)
            const typed_event = JSON.parse(event.value)
            return (
                <BashConfirm
                open={true}
                command={typed_event.command}
                onApprove={() => resolve({approved: true})}
                onReject={() => resolve({approved: false})}
            />
            )
        },
    });

    useRenderTool({
        name: "write_todo",
        agentId: "sakiko",
        parameters: z.object({
            todos: z.array(z.object({
                id: z.string().optional(),
                content: z.string(),
                status: z.string().optional(),
            })),
        }),
        render: ({parameters, status, result}) => {
            if (status === "inProgress") return <div className="text-sm text-muted-foreground">创建任务列表...</div>;
            if (status === "complete") {
                try {
                    const data = JSON.parse(result);
                    if (data.todos) return <TodoList todos={data.todos}/>;
                } catch { /* empty */
                }
            }
            return <TodoList todos={parameters.todos}/>;
        },
    });

    useRenderTool({
        name: "update_todo_status",
        agentId: "sakiko",
        parameters: z.object({
            todo_id: z.string(),
            status: z.enum(["pending", "in_progress", "completed"]),
        }),
        render: ({parameters, status, result}) => {
            if (status === "inProgress") return <div className="text-sm text-muted-foreground">更新任务状态...</div>;
            if (status === "complete") {
                try {
                    const data = JSON.parse(result);
                    return <TodoUpdate todo_id={data.todo_id} status={data.status}/>;
                } catch {

                }
            }
            return <TodoUpdate todo_id={parameters.todo_id} status={parameters.status}/>;
        },
    });

    useRenderTool({
        name: "search_knowledge",
        agentId: "sakiko",
        parameters: z.object({
            query: z.string(),
        }),
        render: ({parameters, status, result}) => {
            if (status === "inProgress") return <div className="text-sm text-muted-foreground">正在检索知识库...</div>;
            if (status === "complete" && result) {
                try {
                    const data = JSON.parse(result)
                    return <KnowledgeSearchResults results={data.results || []}/>
                } catch {
                    return <div className="text-sm text-muted-foreground">{result}</div>
                }
            }
            return <div></div>
        },
    });
    useFrontendTool({
  name: "show_image",
  agentId: "sakiko",
  description: "显示图片",
  parameters: z.object({
    path: z.string().describe("图片路径为/images/xxx.扩展名"),
  }),
  handler: async ({ path }) => {
    return { path };   // ✅ 必须返回一个对象，render 才能拿到
  },
  render: ({ result, status }) => {
    console.log('result', result);

    if (status === "inProgress") {
      return <div className="text-sm text-muted-foreground">正在加载图片...</div>;
    }
    if (status === "complete" && result) {
      return (
        <Card size="sm">
          <CardContent className="p-0 overflow-hidden">
            <img src={JSON.parse(result).path} alt="Generated" className="w-full h-auto rounded-lg"/>
          </CardContent>
        </Card>
      );
    }
    return null;
  },
});
    return (
        <>
            <MemoryConflictHandler/>
            {/*<div className="w-full relative" style={{height: "calc(100vh - 88px)"}}>*/}
            {/*    <Live2DViewer*/}
            {/*        modelPath="mask/model.json"*/}
            {/*        onModelReady={(m) => (modelRef.current = m)}*/}
            {/*    />*/}
            {/*</div>*/}
            <CopilotChat
                threadId={threadId || undefined}
                labels={{
                    modalHeaderTitle: "Assistant",
                    welcomeMessageText: "想和小祥说些什么?",
                    chatInputPlaceholder: "Hello,World",
                }}
            />
        </>
    );
}
