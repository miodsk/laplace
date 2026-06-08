import {Card, CardContent} from "@/components/ui/card"
import {Button} from "@/components/ui/button"
import {Image, Download, X, Maximize2} from "lucide-react"
import {useState} from "react"

interface ImageResult {
    url?: string
    base64?: string
    prompt?: string
}

interface ImageGalleryProps {
    images: ImageResult[]
    prompt?: string
}

export function ImageGallery({images, prompt}: ImageGalleryProps) {
    const [expanded, setExpanded] = useState<string | null>(null)

    if (!images || images.length === 0) {
        return <div className="text-sm text-muted-foreground">未生成图片</div>
    }

    const getImageSrc = (img: ImageResult) => {
        if (img.url) return img.url
        if (img.base64) return `data:image/png;base64,${img.base64}`
        return ""
    }

    return (
        <>
            <div className="space-y-2">
                {prompt && (
                    <p className="text-xs text-muted-foreground">提示词：{prompt}</p>
                )}
                <div className={`grid gap-2 ${images.length === 1 ? "grid-cols-1" : "grid-cols-2"}`}>
                    {images.map((img, i) => {
                        const src = getImageSrc(img)
                        return (
                            <Card key={i} size="sm" className="overflow-hidden">
                                <CardContent className="p-0 relative group">
                                    <img
                                        src={src}
                                        alt={img.prompt || `Generated ${i + 1}`}
                                        className="w-full h-auto rounded-lg"
                                    />
                                    <div className="absolute top-2 right-2 flex gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
                                        <Button
                                            variant="secondary"
                                            size="icon"
                                            className="h-7 w-7 bg-black/50 hover:bg-black/70"
                                            onClick={() => setExpanded(src)}
                                        >
                                            <Maximize2 className="h-3.5 w-3.5 text-white"/>
                                        </Button>
                                        <a href={src} download={`image-${i + 1}.png`}>
                                            <Button
                                                variant="secondary"
                                                size="icon"
                                                className="h-7 w-7 bg-black/50 hover:bg-black/70"
                                            >
                                                <Download className="h-3.5 w-3.5 text-white"/>
                                            </Button>
                                        </a>
                                    </div>
                                </CardContent>
                            </Card>
                        )
                    })}
                </div>
            </div>

            {/* Lightbox */}
            {expanded && (
                <div
                    className="fixed inset-0 z-50 flex items-center justify-center bg-black/80"
                    onClick={() => setExpanded(null)}
                >
                    <div className="relative max-w-[90vw] max-h-[90vh]">
                        <img src={expanded} alt="Expanded" className="max-w-full max-h-[90vh] object-contain rounded-lg"/>
                        <Button
                            variant="secondary"
                            size="icon"
                            className="absolute top-3 right-3 h-8 w-8 bg-black/50 hover:bg-black/70"
                            onClick={() => setExpanded(null)}
                        >
                            <X className="h-4 w-4 text-white"/>
                        </Button>
                    </div>
                </div>
            )}
        </>
    )
}
