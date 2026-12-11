<script lang="ts">
	import { resolve } from '$app/paths';
	import { enhance } from '$app/forms';
	import { tick } from 'svelte';
	import Field from './Field.svelte';
	import { DESCRIPTION_MAX_LENGTH, PRIORITIES, STATUSES, TITLE_MAX_LENGTH } from '#lib/tickets.ts';
	import type { FieldErrors, TicketFormValues, User } from '#lib/types.ts';

	interface Props {
		values: TicketFormValues;
		errors?: FieldErrors;
		message?: string;
		users: User[];
		/** Edit mode shows the status field; new tickets always start as open. */
		showStatus?: boolean;
		submitLabel: string;
		pendingLabel: string;
		/** Assignee that may no longer be in `users` (e.g. deactivated). */
		currentAssignee?: { id: number; username: string | null } | null;
	}

	let {
		values,
		errors = {},
		message,
		users,
		showStatus = false,
		submitLabel,
		pendingLabel,
		currentAssignee = null
	}: Props = $props();

	let pending = $state(false);
	let formElement: HTMLFormElement;
	let summary: HTMLElement | undefined = $state();

	const formErrors = $derived([...(errors.form ?? []), ...(message ? [message] : [])]);
	const extraAssignee = $derived(
		currentAssignee && !users.some((u) => u.id === currentAssignee.id) ? currentAssignee : null
	);

	async function focusProblem() {
		await tick();
		const firstInvalid = formElement.querySelector<HTMLElement>('[aria-invalid="true"]');
		(firstInvalid ?? summary)?.focus();
	}
</script>

<form
	method="POST"
	novalidate
	bind:this={formElement}
	aria-busy={pending}
	use:enhance={() => {
		pending = true;
		return async ({ result, update }) => {
			// Keep what the person typed; failures re-render with server values.
			await update({ reset: false });
			pending = false;
			if (result.type === 'failure') await focusProblem();
		};
	}}
>
	{#if formErrors.length > 0}
		<div class="alert" role="alert" tabindex="-1" bind:this={summary}>
			<strong>The ticket could not be saved.</strong>
			<ul>
				{#each formErrors as error (error)}
					<li>{error}</li>
				{/each}
			</ul>
		</div>
	{/if}

	<Field
		name="title"
		label="Title"
		required
		hint="Up to {TITLE_MAX_LENGTH} characters."
		errors={errors.title}
	>
		{#snippet children({ id, describedBy, invalid })}
			<input
				{id}
				name="title"
				type="text"
				value={values.title}
				maxlength={TITLE_MAX_LENGTH}
				autocomplete="off"
				aria-describedby={describedBy}
				aria-invalid={invalid}
			/>
		{/snippet}
	</Field>

	<Field
		name="description"
		label="Description"
		hint="Optional. Up to {DESCRIPTION_MAX_LENGTH} characters."
		errors={errors.description}
	>
		{#snippet children({ id, describedBy, invalid })}
			<textarea
				{id}
				name="description"
				rows="6"
				maxlength={DESCRIPTION_MAX_LENGTH}
				aria-describedby={describedBy}
				aria-invalid={invalid}>{values.description}</textarea
			>
		{/snippet}
	</Field>

	<div class="row">
		<Field name="priority" label="Priority" errors={errors.priority}>
			{#snippet children({ id, describedBy, invalid })}
				<select {id} name="priority" aria-describedby={describedBy} aria-invalid={invalid}>
					{#each PRIORITIES as option (option.value)}
						<option value={option.value} selected={values.priority === option.value}>
							{option.label}
						</option>
					{/each}
				</select>
			{/snippet}
		</Field>

		{#if showStatus}
			<Field name="status" label="Status" errors={errors.status}>
				{#snippet children({ id, describedBy, invalid })}
					<select {id} name="status" aria-describedby={describedBy} aria-invalid={invalid}>
						{#each STATUSES as option (option.value)}
							<option value={option.value} selected={values.status === option.value}>
								{option.label}
							</option>
						{/each}
					</select>
				{/snippet}
			</Field>
		{/if}

		<Field name="assignee" label="Assignee" errors={errors.assignee}>
			{#snippet children({ id, describedBy, invalid })}
				<select {id} name="assignee" aria-describedby={describedBy} aria-invalid={invalid}>
					<option value="" selected={values.assignee === ''}>Unassigned</option>
					{#if extraAssignee}
						<option
							value={String(extraAssignee.id)}
							selected={values.assignee === String(extraAssignee.id)}
						>
							{extraAssignee.username ?? `User ${extraAssignee.id}`} (inactive)
						</option>
					{/if}
					{#each users as user (user.id)}
						<option value={String(user.id)} selected={values.assignee === String(user.id)}>
							{user.username}
						</option>
					{/each}
				</select>
			{/snippet}
		</Field>
	</div>

	<div class="actions">
		<button type="submit" class="primary" disabled={pending}>
			{pending ? pendingLabel : submitLabel}
		</button>
		<a class="cancel" href={resolve('/')}>Cancel</a>
		<span class="pending-note" role="status">{pending ? 'Saving, please wait.' : ''}</span>
	</div>
</form>

<style>
	form {
		display: grid;
		gap: 1.25rem;
		max-width: 44rem;
	}
	.alert {
		border: 2px solid var(--danger);
		background: var(--danger-bg);
		border-radius: 0.5rem;
		padding: 0.75rem 1rem;
	}
	.alert ul {
		margin: 0.25rem 0 0;
		padding-left: 1.25rem;
	}
	.row {
		display: grid;
		gap: 1.25rem;
		grid-template-columns: repeat(auto-fit, minmax(12rem, 1fr));
	}
	.actions {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 1rem;
	}
	.pending-note {
		color: var(--muted);
	}
</style>
