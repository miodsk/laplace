import type {RefObject} from "react";
import {useState} from "react";
import {Live2DModel} from "untitled-pixi-live2d-engine/cubism-legacy";
import {
    Select,
    SelectContent,
    SelectGroup,
    SelectItem,
    SelectLabel,
    SelectTrigger,
    SelectValue,
} from "@/components/ui/select";

interface Live2DControlsProps {
    modelRef: RefObject<Live2DModel | null>;
}

interface MotionGroup {
    label: string;
    emoji: string;
    items: { key: string; name: string }[];
}

const MOTION_GROUPS: MotionGroup[] = [
    {
        label: "微笑",
        emoji: "😊",
        items: ["smile01", "smile02", "smile03", "smile04", "smile05", "smile06", "smile07"].map(k => ({
            key: k,
            name: k
        })),
    },
    {
        label: "哭泣",
        emoji: "😢",
        items: ["cry01", "cry02", "cry03", "cry04", "cry05", "cry06"].map(k => ({key: k, name: k})),
    },
    {
        label: "生气",
        emoji: "😠",
        items: ["angry01", "angry02", "angry03", "angry04", "angry05", "angry06", "angry07"].map(k => ({
            key: k,
            name: k
        })),
    },
    {
        label: "不高兴",
        emoji: "😒",
        items: [
            "nf01", "nf02", "nf03", "nf04", "nf05",
            "nf_left01", "nf_right01",
        ].map(k => ({key: k, name: k})),
    },
    {
        label: "很不高兴",
        emoji: "😤",
        items: [
            "nnf01", "nnf02", "nnf03", "nnf04", "nnf05",
            "nnf_left01", "nnf_right01",
        ].map(k => ({key: k, name: k})),
    },
    {
        label: "其他",
        emoji: "🎭",
        items: [
            "idle01", "bye01", "bye02", "nod01", "kime01",
            "sad01", "sad02", "serious01", "serious02",
            "shame01", "shame02", "sigh01", "sigh02",
            "surprised01", "surprised02",
            "thinking01", "thinking02", "odoodo01",
        ].map(k => ({key: k, name: k})),
    },
];

const EXPRESSIONS = [
    "default", "angry01", "angry02", "angry07",
    "cry01", "cry02", "cry03", "cry04",
    "idle01", "kime01", "odoodo01",
    "sad01", "sad02", "serious01", "serious02",
    "shame01", "shame02", "sigh01", "sigh02",
    "smile01", "smile02", "smile03", "smile04", "smile05", "smile06",
    "surprised01", "surprised02", "thinking01", "thinking02",
];

export default function Live2DControls({modelRef}: Live2DControlsProps) {
    const [motionKey, setMotionKey] = useState("");
    const [exprKey, setExprKey] = useState("");

    function handleMotion(value: string) {
        setMotionKey(value);
        modelRef.current?.motion?.(value);
    }

    function handleExpression(value: string) {
        setExprKey(value);
        modelRef.current?.expression?.(value);
    }

    return (
        <div className="fixed bottom-4 left-1/2 -translate-x-1/2 flex gap-3 z-50">
            <Select value={motionKey} onValueChange={handleMotion}>
                <SelectTrigger className="w-36 bg-white/90 border-white/20 shadow-md">
                    <SelectValue placeholder="🎬 选择动作"/>
                </SelectTrigger>
                <SelectContent position="popper">
                    {MOTION_GROUPS.map((group) => (
                        <SelectGroup key={group.label}>
                            <SelectLabel>{group.emoji} {group.label}</SelectLabel>
                            {group.items.map((item) => (
                                <SelectItem key={item.key} value={item.key}>
                                    {item.name}
                                </SelectItem>
                            ))}
                        </SelectGroup>
                    ))}
                </SelectContent>
            </Select>

            <Select value={exprKey} onValueChange={handleExpression}>
                <SelectTrigger className="w-36 bg-white/90 border-white/20 shadow-md">
                    <SelectValue placeholder="🎭 选择表情"/>
                </SelectTrigger>
                <SelectContent position="popper">
                    {EXPRESSIONS.map((name) => (
                        <SelectItem key={name} value={name}>
                            {name}
                        </SelectItem>
                    ))}
                </SelectContent>
            </Select>
        </div>
    );
}
