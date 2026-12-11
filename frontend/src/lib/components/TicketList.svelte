<script lang="ts">
	import { resolve } from '$app/paths';
	import PriorityBadge from './PriorityBadge.svelte';
	import StatusBadge from './StatusBadge.svelte';
	import { formatDateTime } from '#lib/tickets.ts';
	import type { Ticket } from '#lib/types.ts';

	let { tickets }: { tickets: Ticket[] } = $props();
</script>

<!-- Wide screens: a real table. Narrow screens: a stacked list (the other one is display:none, so assistive tech sees only one). -->
<div class="table-view">
	<table>
		<caption class="sr-only">Tickets, newest first</caption>
		<thead>
			<tr>
				<th scope="col">Title</th>
				<th scope="col">Status</th>
				<th scope="col">Priority</th>
				<th scope="col">Assignee</th>
				<th scope="col">Updated</th>
			</tr>
		</thead>
		<tbody>
			{#each tickets as ticket (ticket.id)}
				<tr>
					<th scope="row">
						<a href={resolve('/tickets/[id=ticketId]', { id: String(ticket.id) })}>
							{ticket.title}
						</a>
					</th>
					<td><StatusBadge status={ticket.status} /></td>
					<td><PriorityBadge priority={ticket.priority} /></td>
					<td>{ticket.assignee_username ?? 'Unassigned'}</td>
					<td>
						<time datetime={ticket.updated_at}>{formatDateTime(ticket.updated_at)}</time>
					</td>
				</tr>
			{/each}
		</tbody>
	</table>
</div>

<ul class="card-view" aria-label="Tickets, newest first">
	{#each tickets as ticket (ticket.id)}
		<li>
			<a class="title" href={resolve('/tickets/[id=ticketId]', { id: String(ticket.id) })}>
				{ticket.title}
			</a>
			<dl>
				<dt>Status</dt>
				<dd><StatusBadge status={ticket.status} /></dd>
				<dt>Priority</dt>
				<dd><PriorityBadge priority={ticket.priority} /></dd>
				<dt>Assignee</dt>
				<dd>{ticket.assignee_username ?? 'Unassigned'}</dd>
				<dt>Updated</dt>
				<dd><time datetime={ticket.updated_at}>{formatDateTime(ticket.updated_at)}</time></dd>
			</dl>
		</li>
	{/each}
</ul>

<style>
	table {
		width: 100%;
		border-collapse: collapse;
	}
	th,
	td {
		text-align: left;
		padding: 0.65rem 0.75rem;
		border-bottom: 1px solid var(--border);
		vertical-align: top;
	}
	thead th {
		border-bottom: 2px solid var(--border-strong);
		font-size: 0.875rem;
	}
	tbody th {
		font-weight: 600;
		overflow-wrap: anywhere;
	}
	.card-view {
		display: none;
		list-style: none;
		margin: 0;
		padding: 0;
		gap: 0.75rem;
	}
	.card-view li {
		border: 1px solid var(--border-strong);
		border-radius: 0.5rem;
		padding: 0.75rem 1rem;
	}
	.title {
		font-weight: 600;
		overflow-wrap: anywhere;
	}
	dl {
		display: grid;
		grid-template-columns: max-content 1fr;
		gap: 0.25rem 1rem;
		margin: 0.5rem 0 0;
	}
	dt {
		color: var(--muted);
	}
	dd {
		margin: 0;
	}
	@media (max-width: 40rem) {
		.table-view {
			display: none;
		}
		.card-view {
			display: grid;
		}
	}
</style>
