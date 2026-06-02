import {useCallback, useEffect, useRef} from "react";
import {Live2DModel} from "untitled-pixi-live2d-engine/cubism-legacy";
import {Application} from "pixi.js";

interface Live2DViewerProps {
    modelPath: string;
    onModelReady?: (model: Live2DModel) => void;
}

export default function Live2DViewer({modelPath, onModelReady}: Live2DViewerProps) {
    const containerRef = useRef<HTMLDivElement>(null);
    const callbackRef = useRef(onModelReady);
    callbackRef.current = onModelReady;

    useEffect(() => {
        const container = containerRef.current;
        if (!container) return;

        let app: Application | null = null;
        let ro: ResizeObserver | null = null;
        let mounted = true;

        async function setup() {
            try {
                const _app = new Application();
                await _app.init({
                    resizeTo: container as HTMLElement,
                    preference: "webgl",
                    autoDensity: true,
                    resolution: window.devicePixelRatio,
                    backgroundAlpha: 0,
                });

                if (!mounted) {
                    _app.destroy(true, {children: true});
                    return;
                }

                app = _app;
                container?.appendChild(app.canvas);

                const model = await Live2DModel.from(modelPath);

                if (!mounted) return;

                model.anchor.set(0.5);
                const baseScale = Math.min(app.screen.width, app.screen.height) / 600;
                model.scale.set(baseScale);
                model.position.set(app.screen.width / 2, app.screen.height / 2);
                app.stage.addChild(model);

                callbackRef.current?.(model);

                ro = new ResizeObserver((entries) => {
                    const entry = entries[0];
                    if (!entry || !app || !model) return;
                    const {width, height} = entry.contentRect;
                    if (width && height) {
                        const s = Math.min(width, height) / 1600;
                        model.scale.set(s);
                        model.position.set(width / 2, height / 2);
                    }
                });
                ro.observe(container as HTMLElement);
            } catch (err) {
                console.error("Live2D initialization failed:", err);
            }
        }

        setup();

        return () => {
            mounted = false;
            if (ro) ro.disconnect();
            if (app) {
                try {
                    app.destroy(true, {children: true});
                } catch {
                    // pixi destroy cleanup issue — ignore
                }
            }
        };
    }, [modelPath]);

    return <div ref={containerRef} className="w-full h-full"/>;
}
