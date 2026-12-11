import adapter from '@sveltejs/adapter-node';
import { sveltekit } from '@sveltejs/kit/vite';
import { defineConfig } from 'vite';

export default defineConfig({
	plugins: [
		sveltekit({
			compilerOptions: {
				// Force runes mode for the project, except for libraries. Can be removed in svelte 6.
				runes: ({ filename }) =>
					filename.split(/[/\\]/).includes('node_modules') ? undefined : true
			},

			// Node server output, the deployable target for a Docker image.
			adapter: adapter(),

			// SvelteKit adds nonces/hashes for its own inline scripts, so no
			// 'unsafe-inline' scripts are needed.
			csp: {
				mode: 'auto',
				directives: {
					'default-src': ['self'],
					'script-src': ['self'],
					// Svelte transitions and inline style attributes need this.
					'style-src': ['self', 'unsafe-inline'],
					'img-src': ['self', 'data:'],
					'font-src': ['self'],
					'connect-src': ['self'],
					'object-src': ['none'],
					'base-uri': ['self'],
					'form-action': ['self'],
					'frame-ancestors': ['none']
				}
			}
		})
	],
	server: {
		host: '0.0.0.0',
		port: 5173,
		strictPort: true,
		// Bind mounts from macOS VMs (e.g. Colima) don't forward file events,
		// so poll for changes to keep hot reload working.
		watch: { usePolling: true, interval: 300 }
	}
});
