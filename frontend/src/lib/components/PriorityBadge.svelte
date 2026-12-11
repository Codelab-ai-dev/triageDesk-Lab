<script lang="ts">
	import { priorityLabel } from '#lib/tickets.ts';

	let { priority }: { priority: string } = $props();

	const marks: Record<string, string> = { low: '▽', medium: '◇', high: '△', critical: '▲▲' };
</script>

<span class="priority priority-{priority}">
	<span aria-hidden="true">{marks[priority] ?? ''}</span>
	{priorityLabel(priority)}
</span>

<style>
	.priority {
		white-space: nowrap;
		font-weight: 600;
	}
	.priority-low {
		color: #374151;
	}
	.priority-medium {
		color: #1e40af;
	}
	.priority-high {
		color: #8a3b00;
	}
	.priority-critical {
		color: #b42318;
	}
</style>
