// Shapes of the Django API (docs/api.md) and of the form state shared between
// SvelteKit server code and components. Contains no secrets, safe for the client.

export type TicketPriority = 'low' | 'medium' | 'high' | 'critical';
export type TicketStatus = 'open' | 'in_progress' | 'resolved' | 'closed';

export interface Ticket {
	id: number;
	title: string;
	description: string;
	priority: TicketPriority;
	status: TicketStatus;
	assignee: number | null;
	assignee_username: string | null;
	created_at: string;
	updated_at: string;
}

export interface User {
	id: number;
	username: string;
}

/** Writable ticket fields, as sent to the API. */
export interface TicketPayload {
	title: string;
	description: string;
	priority: TicketPriority;
	status: TicketStatus;
	assignee: number | null;
}

export const FORM_FIELDS = ['title', 'description', 'priority', 'status', 'assignee'] as const;
export type FormField = (typeof FORM_FIELDS)[number];

/** Raw form values (strings, as a browser submits them). */
export type TicketFormValues = Record<FormField, string>;

/** Messages per field; `form` holds errors that belong to no single field. */
export type FieldErrors = Partial<Record<FormField | 'form', string[]>>;

/** What a failed form action sends back so the form can re-render. */
export interface TicketFormState {
	values: TicketFormValues;
	errors: FieldErrors;
	message?: string;
}
