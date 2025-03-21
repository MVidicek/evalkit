<script lang="ts">
	import Badge from './Badge.svelte';
	import type { ExampleDetail } from '$lib/types';

	export let example: ExampleDetail | null = null;
	export let models: string[] = [];

	function getScore(model: string): number {
		if (!example?.scores[model]) return 0;
		const values = Object.values(example.scores[model]).map(s => s.score);
		return values.length > 0 ? values.reduce((a, b) => a + b, 0) / values.length : 0;
	}
</script>

{#if example}
	<div class="bg-white rounded-lg shadow p-4">
		<h3 class="text-sm font-medium text-gray-700 mb-3">Model Comparison</h3>

		<div class="mb-3 p-3 bg-gray-50 rounded text-sm">
			<span class="font-medium text-gray-600">Input:</span>
			<span class="text-gray-900">{JSON.stringify(example.input)}</span>
			{#if example.expected}
				<div class="mt-1">
					<span class="font-medium text-gray-600">Expected:</span>
					<span class="text-gray-900">{example.expected}</span>
				</div>
			{/if}
		</div>

		<div class="grid gap-4" style="grid-template-columns: repeat({Math.min(models.length, 3)}, 1fr)">
			{#each models as model}
				<div class="border border-gray-200 rounded-lg p-3">
					<div class="flex items-center justify-between mb-2">
						<h4 class="text-sm font-medium text-gray-800">{model}</h4>
						<Badge score={getScore(model)} />
					</div>
					<div class="text-sm text-gray-700 bg-gray-50 p-2 rounded whitespace-pre-wrap max-h-48 overflow-y-auto">
						{example.outputs[model] || 'No output'}
					</div>
					{#if example.scores[model]}
						<div class="mt-2 space-y-1">
							{#each Object.entries(example.scores[model]) as [scorer, result]}
								<div class="flex items-center justify-between text-xs">
									<span class="text-gray-500">{scorer}:</span>
									<span class="font-medium">{(result.score * 100).toFixed(0)}%</span>
								</div>
								{#if result.reasoning}
									<p class="text-xs text-gray-400 italic">{result.reasoning}</p>
								{/if}
							{/each}
						</div>
					{/if}
				</div>
			{/each}
		</div>
	</div>
{:else}
	<div class="bg-white rounded-lg shadow p-8 text-center text-sm text-gray-500">
		Click a row in the grid above to compare model outputs
	</div>
{/if}
