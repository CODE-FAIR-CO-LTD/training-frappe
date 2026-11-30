import path from 'node:path'
import vue from '@vitejs/plugin-vue'
import frappeui from 'frappe-ui/vite'
import { defineConfig } from 'vite'

// Where the Frappe site is reachable from this machine. With Frappe Manager the site is
// served by nginx on port 80; with `bench start` it is usually http://127.0.0.1:8000.
const FRAPPE_SERVER = process.env.FRAPPE_SERVER || 'http://127.0.0.1:80'

export default defineConfig({
	plugins: [
		frappeui({
			// frappe-ui's proxy derives the port from sites/common_site_config.json, which is
			// not available when frontend/ lives outside a bench (as in this repo). We define
			// the proxy explicitly below instead.
			frappeProxy: false,
			// In production builds, inject `window[key] = ...` for every key of `boot`
			// (see factory_training/www/maintenance.py), e.g. window.csrf_token.
			jinjaBootData: true,
			buildConfig: {
				outDir: path.resolve(__dirname, '../factory_training/public/frontend'),
				indexHtmlPath: path.resolve(__dirname, '../factory_training/www/maintenance.html'),
				baseUrl: '/assets/factory_training/frontend/',
			},
		}),
		vue(),
	],
	resolve: {
		alias: { '@': path.resolve(__dirname, 'src') },
	},
	server: {
		// 127.0.0.1 (not "localhost", which may resolve to IPv6 ::1 only): browsers resolve
		// factory-training.localhost to 127.0.0.1. Not 0.0.0.0: no need to expose it on the network.
		host: '127.0.0.1',
		port: 8080,
		// Forward backend URLs to Frappe. The browser's Host header is kept (no changeOrigin),
		// so open http://factory-training.localhost:8080/maintenance and Frappe knows the site.
		proxy: {
			'^/(api|app|assets|files|private|login|socket.io)': {
				target: FRAPPE_SERVER,
				ws: true,
			},
		},
	},
})
