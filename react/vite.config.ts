import {defineConfig} from 'vite'
import react, {reactCompilerPreset} from '@vitejs/plugin-react'
import babel from '@rolldown/plugin-babel'
import tailwindcss from '@tailwindcss/vite'
import path from 'node:path'

export default defineConfig({
    resolve: {
        alias: {
            '@': path.resolve(import.meta.dirname, 'src'),
        },
    },
    plugins: [
        react(),
        tailwindcss(),
        babel({presets: [reactCompilerPreset()]})
    ],
    server: {
        host: '127.0.0.1',
        port: 5173
    }
})
