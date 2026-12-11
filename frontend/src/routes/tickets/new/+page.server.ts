import { error, fail, redirect } from '@sveltejs/kit';
import {
	ApiUnavailableError,
	createTicket,
	listUsers,
	UNAVAILABLE_MESSAGE
} from '#lib/server/api.ts';
import { readValues, toPayload } from '#lib/server/forms.ts';
import type { TicketFormState } from '#lib/types.ts';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async () => {
	try {
		return { users: await listUsers() };
	} catch (e) {
		if (e instanceof ApiUnavailableError) error(503, UNAVAILABLE_MESSAGE);
		throw e;
	}
};

export const actions: Actions = {
	default: async ({ request }) => {
		const values = readValues(await request.formData());
		try {
			// New tickets always start as open: the form has no status field.
			const result = await createTicket(toPayload(values, ['status']));
			if (!result.ok) {
				const errors = 'errors' in result ? result.errors : {};
				return fail(400, { values, errors } satisfies TicketFormState);
			}
			redirect(303, `/tickets/${result.ticket.id}?created`);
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
