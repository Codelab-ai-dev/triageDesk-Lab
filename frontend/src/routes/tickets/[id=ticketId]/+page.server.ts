import { error, fail } from '@sveltejs/kit';
import {
	ApiUnavailableError,
	getTicket,
	listUsers,
	UNAVAILABLE_MESSAGE,
	updateTicket
} from '#lib/server/api.ts';
import { changedPayload, readValues } from '#lib/server/forms.ts';
import type { TicketFormState } from '#lib/types.ts';
import type { Actions, PageServerLoad } from './$types';

const NOT_FOUND = 'This ticket does not exist.';

export const load: PageServerLoad = async ({ params, url }) => {
	try {
		const [ticket, users] = await Promise.all([getTicket(params.id), listUsers()]);
		if (!ticket) error(404, NOT_FOUND);
		return { ticket, users, created: url.searchParams.has('created') };
	} catch (e) {
		if (e instanceof ApiUnavailableError) error(503, UNAVAILABLE_MESSAGE);
		throw e;
	}
};

export const actions: Actions = {
	default: async ({ request, params }) => {
		const values = readValues(await request.formData());
		try {
			const current = await getTicket(params.id);
			if (!current) error(404, NOT_FOUND);

			// PATCH only what changed, so an untouched field is never overwritten.
			const changes = changedPayload(values, current);
			if (Object.keys(changes).length === 0) {
				return { values, errors: {}, saved: 'No changes to save.' };
			}

			const result = await updateTicket(params.id, changes);
			if (!result.ok) {
				if ('notFound' in result) error(404, NOT_FOUND);
				return fail(400, { values, errors: result.errors } satisfies TicketFormState);
			}
			return { values, errors: {}, saved: 'Ticket saved.' };
		} catch (e) {
			if (e instanceof ApiUnavailableError) {
				return fail(503, {
					values,
					errors: {},
					message: UNAVAILABLE_MESSAGE
				} satisfies TicketFormState);
			}
			throw e;
		}
	}
};
