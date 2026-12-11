<script lang="ts">
	import TicketForm from '#lib/components/TicketForm.svelte';
	import type { PageProps } from './$types';

	let { data, form }: PageProps = $props();

	const values = $derived(
		form?.values ?? { title: '', description: '', priority: 'medium', status: 'open', assignee: '' }
	);
</script>

<svelte:head>
	<title>New ticket · TriageDesk</title>
</svelte:head>

<h1>New ticket</h1>

<TicketForm
	{values}
	errors={form?.errors}
	message={form?.message}
	users={data.users}
	submitLabel="Create ticket"
	pendingLabel="Creating…"
/>
