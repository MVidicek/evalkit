<script lang="ts">
	import { createEventDispatcher } from 'svelte';
	import Badge from './Badge.svelte';
	import type { ExampleDetail } from '$lib/types';

	export let examples: ExampleDetail[] = [];
	export let models: string[] = [];
	export let scorerNames: string[] = [];

	const dispatch = createEventDispatcher();

	function getExampleScore(example: ExampleDetail, model: string): number {
		const modelScores = example.scores[model];
		if (!modelScores) return 0;
		const values = Object.values(modelScores).map(s => s.score);
		return values.length > 0 ? values.reduce((a, b) => a + b, 0) / values.length : 0;
	}

	function getInputPreview(input: Record<string, unknown>): string {
		const values = Object.values(input);
		const text = values.map(String).join(', ');
		return text.length > 60 ? text.slice(0, 60) + '...' : text;
	}

	function scoreClass(score: number): string {
		if (score >= 0.8) return 'bg-green-100 text-green-800';
		if (score >= 0.5) return 'bg-yellow-100 text-yellow-800';
		return 'bg-red-100 text-red-800';
	}
</script>

<div class="overflow-x-auto bg-white rounded-lg shadow">
	<table class="min-w-full divide-y divide-gray-200">
		<thead class="bg-gray-50">
			<tr>
				<th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">#</th>
				<th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Input</th>
				<th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Expected</th>
				{#each models as model}
					<th class="px-4 py-3 text-center text-xs font-medium text-gray-500 uppercase">{model}</th>
				{/each}
			</tr>
		</thead>
		<tbody class="bg-white divide-y divide-gray-200">
			{#each examples as example, idx}
				<tr
					class="cursor-pointer hover:bg-gray-50"
					on:click={() => dispatch('select', example)}
				>
					<td class="px-4 py-3 text-sm text-gray-500">{idx + 1}</td>
					<td class="px-4 py-3 text-sm text-gray-900 max-w-xs truncate">
						{getInputPreview(example.input)}
					</td>
					<td class="px-4 py-3 text-sm text-gray-600 max-w-[120px] truncate">
						{example.expected || '-'}
					</td>
					{#each models as model}
						<td class="px-4 py-3 text-center">
							{@const score = getExampleScore(example, model)}
							<span class="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium {scoreClass(score)}">
								{(score * 100).toFixed(0)}%
							</span>
						</td>
					{/each}
				</tr>
			{/each}
		</tbody>
	</table>
</div>
