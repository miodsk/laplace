import {Terminal, AlertCircle} from "lucide-react"
import {
    AlertDialog,
    AlertDialogAction,
    AlertDialogCancel,
    AlertDialogContent,
    AlertDialogDescription,
    AlertDialogFooter,
    AlertDialogHeader,
    AlertDialogMedia,
    AlertDialogTitle,
} from "@/components/ui/alert-dialog"

interface BashConfirmProps {
    open: boolean
    command: string
    onApprove: () => void
    onReject: () => void
}

export function BashConfirm({open, command, onApprove, onReject}: BashConfirmProps) {
    return (
        <AlertDialog open={open}>
            <AlertDialogContent>
                <AlertDialogHeader>
                    <AlertDialogMedia>
                        <AlertCircle className="text-yellow-500"/>
                    </AlertDialogMedia>
                    <AlertDialogTitle>确认执行命令？</AlertDialogTitle>
                    <AlertDialogDescription>
                        <div className="flex items-start gap-2 rounded-md bg-muted px-3 py-2 mt-2">
                            <Terminal className="h-4 w-4 mt-0.5 text-muted-foreground shrink-0"/>
                            <code className="text-sm break-all text-foreground">{command}</code>
                        </div>
                    </AlertDialogDescription>
                </AlertDialogHeader>
                <AlertDialogFooter>
                    <AlertDialogCancel onClick={onReject}>拒绝</AlertDialogCancel>
                    <AlertDialogAction onClick={onApprove}>批准</AlertDialogAction>
                </AlertDialogFooter>
            </AlertDialogContent>
        </AlertDialog>
    )
}
