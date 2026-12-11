<script lang="ts">
	import { statusLabel } from '#lib/tickets.ts';

	let { status }: { status: string } = $props();
</script>

<!-- The text label carries the meaning; colour and glyph only reinforce it. -->
<span class="badge status-{status}">{statusLabel(status)}</span>

<style>
	.badge {
		display: inline-block;
		padding: 0.1rem 0.55rem;
		border: 1px solid currentColor;
		border-radius: 999px;
		font-size: 0.85rem;
		font-weight: 600;
		white-space: nowrap;
	}
	.status-open {
		color: #1e40af;
		background: #eff6ff;
	}
	.status-in_progress {
		color: #8a3b00;
		background: #fff7ed;
		border-style: dashed;
	}
	.status-resolved {
		color: #166534;
		background: #f0fdf4;
	}
	.status-closed {
		color: #374151;
		background: #f3f4f6;
		border-style: dotted;
	}
</style>
