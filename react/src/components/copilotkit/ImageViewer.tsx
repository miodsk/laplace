import {useRenderTool} from "@copilotkit/react-core/v2";
import {z} from "zod";
import {Card, CardContent} from "@/components/ui/card";

export function ImageViewer() {
    useRenderTool({
        name: "show_image",
        agentId: "sakiko",
        parameters: z.object({
            path: z.string(),
        }),
        render: ({parameters, status}) => {
            if (status === "inProgress") return <div className="text-sm text-muted-foreground">正在加载图片...</div>;
            if (status === "complete") {
                return (
                    <Card size="sm">
                        <CardContent className="p-0 overflow-hidden">
                            <img src={parameters.path} alt="Generated" className="w-full h-auto rounded-lg"/>
                        </CardContent>
                    </Card>
                )
            }
            return (<div></div>)
        },
    });

    return null;
}
