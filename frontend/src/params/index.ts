import { defineParams } from '@sveltejs/kit/params';

export const params = defineParams({
	// Only positive integers reach the API; anything else is a plain 404.
	ticketId: (param) => (/^[1-9]\d{0,9}$/.test(param) ? param : undefined)
});
