<script lang="ts">
	import { resolve } from '$app/paths';
	import TicketList from '#lib/components/TicketList.svelte';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
</script>

<svelte:head>
	<title>Tickets · TriageDesk</title>
</svelte:head>

<div class="heading">
	<h1>Tickets</h1>
	<a class="button primary" href={resolve('/tickets/new')}>New ticket</a>
</div>

{#if data.tickets.length === 0}
	<section class="empty">
		<h2>No tickets yet</h2>
		<p>Create the first ticket to start triaging.</p>
		<a class="button primary" href={resolve('/tickets/new')}>Create a ticket</a>
	</section>
{:else}
	<TicketList tickets={data.tickets} />
{/if}

<style>
	.heading {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		justify-content: space-between;
		gap: 0.5rem 1rem;
		margin-bottom: 1rem;
	}
	.heading h1 {
		margin: 0;
	}
	.empty {
		border: 2px dashed var(--border-strong);
		border-radius: 0.5rem;
		padding: 2rem 1.25rem;
		text-align: center;
	}
	.empty h2 {
		margin: 0 0 0.25rem;
	}
</style>
