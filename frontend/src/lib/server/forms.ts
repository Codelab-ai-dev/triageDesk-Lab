import type { Ticket, TicketFormValues, TicketPayload } from '#lib/types.ts';
import { FORM_FIELDS } from '#lib/types.ts';

/** Read the ticket fields of a submitted form as plain strings. */
export function readValues(data: FormData): TicketFormValues {
	const values = {} as TicketFormValues;
	for (const field of FORM_FIELDS) {
		const raw = data.get(field);
		values[field] = typeof raw === 'string' ? raw : '';
	}
	return values;
}

export function valuesFromTicket(ticket: Ticket): TicketFormValues {
	return {
		title: ticket.title,
		description: ticket.description,
		priority: ticket.priority,
		status: ticket.status,
		assignee: ticket.assignee === null ? '' : String(ticket.assignee)
	};
}

/**
 * Convert form strings to an API payload. Values are passed through as they
 * are: the API owns validation, so a bad priority comes back as a field error.
 * Fields in `skip` are left out (the create form has no status field).
 */
export function toPayload(
	values: TicketFormValues,
	skip: (keyof TicketFormValues)[] = []
): Partial<TicketPayload> {
	const payload: Record<string, unknown> = {};
	for (const field of FORM_FIELDS) {
		if (skip.includes(field)) continue;
		if (field === 'assignee') {
			const raw = values.assignee.trim();
			// A non-numeric id is sent as is so the API reports it.
			payload.assignee = raw === '' ? null : /^\d+$/.test(raw) ? Number(raw) : raw;
		} else {
			payload[field] = values[field];
		}
	}
	return payload;
}

/** Only the fields whose value differs from the stored ticket. */
export function changedPayload(values: TicketFormValues, ticket: Ticket): Partial<TicketPayload> {
	const current = valuesFromTicket(ticket);
	const full = toPayload(values);
	const changes: Record<string, unknown> = {};
	for (const field of FORM_FIELDS) {
		if (values[field] !== current[field]) changes[field] = full[field];
	}
	return changes;
}
