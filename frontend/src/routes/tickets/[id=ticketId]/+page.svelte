<script lang="ts">
	import { resolve } from '$app/paths';
	import PriorityBadge from '#lib/components/PriorityBadge.svelte';
	import StatusBadge from '#lib/components/StatusBadge.svelte';
	import TicketForm from '#lib/components/TicketForm.svelte';
	import { formatDateTime } from '#lib/tickets.ts';
	import type { PageProps } from './$types';

	let { data, form }: PageProps = $props();

	// After a failed save show what was typed; otherwise show the stored ticket.
	const failed = $derived(form !== null && form !== undefined && !('saved' in form));
	const values = $derived(
		failed && form
			? form.values
			: {
					title: data.ticket.title,
					description: data.ticket.description,
					priority: data.ticket.priority,
					status: data.ticket.status,
					assignee: data.ticket.assignee === null ? '' : String(data.ticket.assignee)
				}
	);
	const notice = $derived(
		form && 'saved' in form ? form.saved : data.created ? 'Ticket created.' : ''
	);
</script>

<svelte:head>
	<title>{data.ticket.title} · Ticket #{data.ticket.id} · TriageDesk</title>
</svelte:head>

<p class="crumb"><a href={resolve('/')}>← All tickets</a></p>
<h1>{data.ticket.title}</h1>

<p class="meta">
	Ticket #{data.ticket.id} · <StatusBadge status={data.ticket.status} /> ·
	<PriorityBadge priority={data.ticket.priority} /> · Created
	<time datetime={data.ticket.created_at}>{formatDateTime(data.ticket.created_at)}</time> · Updated
	<time datetime={data.ticket.updated_at}>{formatDateTime(data.ticket.updated_at)}</time>
</p>

<div role="status">
	{#if notice}<p class="notice">{notice}</p>{/if}
</div>

<h2>Edit ticket</h2>
<TicketForm
	{values}
	errors={failed ? form?.errors : undefined}
	message={failed ? form?.message : undefined}
	users={data.users}
	showStatus
	submitLabel="Save changes"
	pendingLabel="Saving…"
	currentAssignee={data.ticket.assignee === null
		? null
		: { id: data.ticket.assignee, username: data.ticket.assignee_username }}
/>

<style>
	.crumb {
		margin: 0 0 0.5rem;
	}
	.meta {
		color: var(--muted);
		margin: 0 0 1rem;
	}
	h2 {
		font-size: 1.2rem;
	}
</style>
