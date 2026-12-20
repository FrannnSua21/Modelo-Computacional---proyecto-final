import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import { viteStaticCopy } from 'vite-plugin-static-copy';
export default defineConfig({
    plugins: [
        react(),
        viteStaticCopy({
            targets: [
                { src: 'node_modules/cesium/Build/Cesium/**/*', dest: 'Cesium' }
            ]
        })
    ],
    define: {
        CESIUM_BASE_URL: JSON.stringify('/Cesium')
    },
    server: {
        port: 5173
    }
});
