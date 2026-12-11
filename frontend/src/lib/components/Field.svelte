<script lang="ts">
	import type { Snippet } from 'svelte';

	interface Props {
		name: string;
		label: string;
		hint?: string;
		required?: boolean;
		errors?: string[];
		children: Snippet<[{ id: string; describedBy: string | undefined; invalid: boolean }]>;
	}

	let { name, label, hint, required = false, errors = [], children }: Props = $props();

	const id = $derived(`field-${name}`);
	const hintId = $derived(`${id}-hint`);
	const errorId = $derived(`${id}-error`);
	const invalid = $derived(errors.length > 0);
	const describedBy = $derived(
		[hint ? hintId : '', invalid ? errorId : ''].filter(Boolean).join(' ') || undefined
	);
</script>

<div class="field">
	<label for={id}>
		{label}
		{#if required}<span class="required">(required)</span>{/if}
	</label>
	{#if hint}<p class="hint" id={hintId}>{hint}</p>{/if}
	{@render children({ id, describedBy, invalid })}
	{#if invalid}
		<p class="error" id={errorId}>
			{#each errors as message (message)}
				<span><span class="sr-only">Error:</span>&#32;{message}</span>
			{/each}
		</p>
	{/if}
</div>

<style>
	.field {
		display: grid;
		gap: 0.35rem;
	}
	label {
		font-weight: 600;
	}
	.required {
		font-weight: 400;
		color: var(--muted);
	}
	.hint {
		margin: 0;
		color: var(--muted);
		font-size: 0.875rem;
	}
	.error {
		margin: 0;
		display: grid;
		gap: 0.15rem;
		color: var(--danger);
		font-size: 0.9rem;
		font-weight: 600;
	}
</style>
