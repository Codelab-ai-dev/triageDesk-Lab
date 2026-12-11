import type { TicketPriority, TicketStatus } from './types';

export const PRIORITIES: { value: TicketPriority; label: string }[] = [
	{ value: 'low', label: 'Low' },
	{ value: 'medium', label: 'Medium' },
	{ value: 'high', label: 'High' },
	{ value: 'critical', label: 'Critical' }
];

export const STATUSES: { value: TicketStatus; label: string }[] = [
	{ value: 'open', label: 'Open' },
	{ value: 'in_progress', label: 'In progress' },
	{ value: 'resolved', label: 'Resolved' },
	{ value: 'closed', label: 'Closed' }
];

export const TITLE_MAX_LENGTH = 200;
export const DESCRIPTION_MAX_LENGTH = 5000;

export function priorityLabel(value: string): string {
	return PRIORITIES.find((p) => p.value === value)?.label ?? value;
}

export function statusLabel(value: string): string {
	return STATUSES.find((s) => s.value === value)?.label ?? value;
}

const formatter = new Intl.DateTimeFormat('en-GB', {
	dateStyle: 'medium',
	timeStyle: 'short',
	timeZone: 'UTC'
});

/** Fixed locale and UTC so the server and the browser render identical text. */
export function formatDateTime(iso: string): string {
	const date = new Date(iso);
	return Number.isNaN(date.getTime()) ? iso : `${formatter.format(date)} UTC`;
}
