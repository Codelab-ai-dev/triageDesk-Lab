<script lang="ts">
	import { resolve } from '$app/paths';
	import '../app.css';
	import favicon from '#lib/assets/favicon.svg';
	import { navigating, page } from '$app/state';
	import type { LayoutProps } from './$types';

	let { children }: LayoutProps = $props();

	const path = $derived(page.url.pathname);
</script>

<svelte:head>
	<link rel="icon" href={favicon} />
</svelte:head>

<a class="skip-link" href="#main">Skip to main content</a>

<div class="progress" class:active={navigating.to !== null} aria-hidden="true"></div>
<div class="sr-only" role="status">{navigating.to ? 'Loading page…' : ''}</div>

<header>
	<div class="bar">
		<a class="brand" href={resolve('/')}>TriageDesk</a>
		<nav aria-label="Main">
			<a href={resolve('/')} aria-current={path === '/' ? 'page' : undefined}>Tickets</a>
			<a href={resolve('/tickets/new')} aria-current={path === '/tickets/new' ? 'page' : undefined}>
				New ticket
			</a>
		</nav>
	</div>
</header>

<main id="main" tabindex="-1" aria-busy={navigating.to !== null}>
	{@render children()}
</main>

<style>
	.skip-link {
		position: absolute;
		left: 0.5rem;
		top: -4rem;
		z-index: 20;
		background: #fff;
		padding: 0.6rem 1rem;
		border: 2px solid var(--primary);
		border-radius: 0.375rem;
	}
	.skip-link:focus {
		top: 0.5rem;
	}
	.progress {
		position: fixed;
		inset: 0 0 auto 0;
		height: 4px;
		z-index: 10;
		background: var(--primary);
		transform: scaleX(0);
		transform-origin: left;
		opacity: 0;
		transition: opacity 0.2s;
	}
	.progress.active {
		opacity: 1;
		animation: grow 8s cubic-bezier(0.1, 0.8, 0.2, 1) forwards;
	}
	@keyframes grow {
		to {
			transform: scaleX(0.95);
		}
	}
	header {
		background: var(--surface);
		border-bottom: 1px solid var(--border);
	}
	.bar,
	main {
		max-width: 64rem;
		margin: 0 auto;
		padding: 0.75rem 1rem;
	}
	.bar {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		justify-content: space-between;
		gap: 0.5rem 1.5rem;
	}
	.brand {
		font-weight: 700;
		font-size: 1.2rem;
		color: var(--text);
		text-decoration: none;
	}
	nav {
		display: flex;
		flex-wrap: wrap;
		gap: 0.25rem 1.25rem;
	}
	nav a {
		padding: 0.5rem 0;
	}
	nav a[aria-current='page'] {
		color: var(--text);
		font-weight: 700;
		text-decoration-thickness: 3px;
	}
	main {
		padding-top: 1.5rem;
		padding-bottom: 3rem;
	}
	main:focus {
		outline: none;
	}
</style>
