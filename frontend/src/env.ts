import { defineEnvVars } from '@sveltejs/kit/env';

// Private (server-only) variables: importable solely from `$app/env/private`,
// which SvelteKit refuses to bundle into browser code. Read at runtime.
export const variables = defineEnvVars({
	BACKEND_URL: {
		description: 'Base URL of the Django API, reached over the Docker network.',
		schema: (value) => {
			if (!value) throw new Error('BACKEND_URL must be set');
			return new URL(value).toString();
		}
	},
	DJANGO_API_TOKEN: {
		description: 'Bearer token for the Django API. Never sent to the browser.',
		schema: (value) => {
			if (!value || value.length < 32) {
				throw new Error('DJANGO_API_TOKEN must be set (at least 32 characters)');
			}
			return value;
		}
	}
});
