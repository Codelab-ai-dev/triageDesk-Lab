// Server-only client for the Django API. The `server` directory makes SvelteKit
// refuse any import of this module from browser code, so the token cannot leak.
import { BACKEND_URL, DJANGO_API_TOKEN } from '$app/env/private';
import type { FieldErrors, FormField, Ticket, TicketPayload, User } from '#lib/types.ts';
import { FORM_FIELDS } from '#lib/types.ts';

const TIMEOUT_MS = 5000;

/** The API cannot be used: network failure, timeout, 5xx, 401 or bad config. */
export class ApiUnavailableError extends Error {
	constructor(reason: string) {
		super(reason);
		this.name = 'ApiUnavailableError';
	}
}

export const UNAVAILABLE_MESSAGE =
	'The ticket service is not available right now. Please try again in a moment.';

interface ApiResponse {
	status: number;
	body: unknown;
}

async function request(path: string, init: { method?: string; body?: unknown } = {}) {
	const base = BACKEND_URL;
	const token = DJANGO_API_TOKEN;

	let response: Response;
	try {
		response = await fetch(new URL(path, base), {
			method: init.method ?? 'GET',
			headers: {
				Accept: 'application/json',
				Authorization: `Bearer ${token}`,
				...(init.body === undefined ? {} : { 'Content-Type': 'application/json' })
			},
			body: init.body === undefined ? undefined : JSON.stringify(init.body),
			signal: AbortSignal.timeout(TIMEOUT_MS)
		});
	} catch {
		// Never include the underlying error: it may mention the URL or headers.
		throw new ApiUnavailableError('backend unreachable or timed out');
	}

	let body: unknown = null;
	try {
		body = await response.json();
	} catch {
		// Non-JSON body: handled by the status checks below.
	}
	return { status: response.status, body } satisfies ApiResponse;
}

function unexpected(status: number): never {
	// Log the status only, never the body or headers.
	console.error(`Backend answered an unexpected status: ${status}`);
	throw new ApiUnavailableError(`unexpected status ${status}`);
}

/** Keep only validation messages for known fields; drop everything else. */
export function toFieldErrors(body: unknown): FieldErrors {
	const errors: FieldErrors = {};
	if (typeof body !== 'object' || body === null || Array.isArray(body)) return errors;
	for (const [key, raw] of Object.entries(body)) {
		const messages = (Array.isArray(raw) ? raw : [raw]).filter(
			(m): m is string => typeof m === 'string'
		);
		if (messages.length === 0) continue;
		const target: FormField | 'form' = (FORM_FIELDS as readonly string[]).includes(key)
			? (key as FormField)
			: 'form'; // non_field_errors, detail, unknown keys
		errors[target] = [...(errors[target] ?? []), ...messages];
	}
	return errors;
}

export async function listTickets(): Promise<Ticket[]> {
	const { status, body } = await request('/api/tickets/');
	if (status !== 200 || !Array.isArray(body)) unexpected(status);
	return body as Ticket[];
}

export async function listUsers(): Promise<User[]> {
	const { status, body } = await request('/api/users/');
	if (status !== 200 || !Array.isArray(body)) unexpected(status);
	return body as User[];
}

/** Returns null when the ticket does not exist. */
export async function getTicket(id: string): Promise<Ticket | null> {
	const { status, body } = await request(`/api/tickets/${id}/`);
	if (status === 404) return null;
	if (status !== 200) unexpected(status);
	return body as Ticket;
}

export type WriteResult =
	{ ok: true; ticket: Ticket } | { ok: false; errors: FieldErrors } | { ok: false; notFound: true };

export async function createTicket(payload: Partial<TicketPayload>): Promise<WriteResult> {
	const { status, body } = await request('/api/tickets/', { method: 'POST', body: payload });
	if (status === 201) return { ok: true, ticket: body as Ticket };
	if (status === 400) return { ok: false, errors: toFieldErrors(body) };
	return unexpected(status);
}

export async function updateTicket(
	id: string,
	changes: Partial<TicketPayload>
): Promise<WriteResult> {
	const { status, body } = await request(`/api/tickets/${id}/`, {
		method: 'PATCH',
		body: changes
	});
	if (status === 200) return { ok: true, ticket: body as Ticket };
	if (status === 400) return { ok: false, errors: toFieldErrors(body) };
	if (status === 404) return { ok: false, notFound: true };
	return unexpected(status);
}
