<script lang="ts">
	import { resolve } from '$app/paths';
	import { page } from '$app/state';

	const notFound = $derived(page.status === 404);
	const heading = $derived(notFound ? 'Page not found' : 'Something went wrong');
</script>

<svelte:head>
	<title>{heading} · TriageDesk</title>
</svelte:head>

<section class="error-state" role="alert">
	<h1>{heading}</h1>
	<p>{page.error?.message}</p>
	<p class="actions">
		{#if !notFound}
			<!-- Reloading the same URL is the retry; there is no route to resolve. -->
			<!-- eslint-disable-next-line svelte/no-navigation-without-resolve -->
			<a class="button primary" href={page.url.pathname + page.url.search} data-sveltekit-reload>
				Try again
			</a>
		{/if}
		<a class="button" href={resolve('/')}>Back to tickets</a>
	</p>
</section>

<style>
	.error-state {
		max-width: 40rem;
		border: 2px solid var(--danger);
		background: var(--danger-bg);
		border-radius: 0.5rem;
		padding: 1rem 1.25rem;
	}
	.actions {
		display: flex;
		flex-wrap: wrap;
		gap: 0.75rem;
	}
</style>
