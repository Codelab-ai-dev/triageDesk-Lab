import { error } from '@sveltejs/kit';
import { ApiUnavailableError, listTickets, UNAVAILABLE_MESSAGE } from '#lib/server/api.ts';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async () => {
	try {
		return { tickets: await listTickets() };
	} catch (e) {
		if (e instanceof ApiUnavailableError) error(503, UNAVAILABLE_MESSAGE);
		throw e;
	}
};
