<script lang="ts">
	import { onMount } from 'svelte';
	import { page } from '$app/stores';
	import { getEval } from '$lib/api';
	import { formatDate, formatDuration, formatCost } from '$lib/types';
	import Badge from '$lib/components/Badge.svelte';
	import EvalGrid from '$lib/components/EvalGrid.svelte';
	import ModelComparison from '$lib/components/ModelComparison.svelte';
	import ScoreChart from '$lib/components/ScoreChart.svelte';
	import type { EvalDetail, ExampleDetail } from '$lib/types';

	let eval_: EvalDetail | null = null;
	let loading = true;
	let error = '';
	let selectedExample: ExampleDetail | null = null;

	$: evalId = $page.params.id;

	onMount(async () => {
		try {
			eval_ = await getEval(evalId);
		} catch (e) {
			error = e instanceof Error ? e.message : 'Failed to load eval';
		} finally {
			loading = false;
		}
	});

	function handleExampleSelect(event: CustomEvent<ExampleDetail>) {
		selectedExample = event.detail;
	}
</script>

<svelte:head>
	<title>EvalKit - Eval {evalId}</title>
</svelte:head>

<div class="max-w-6xl">
	<div class="flex items-center gap-3 mb-6">
		<a href="/evals" class="text-gray-400 hover:text-gray-600">
			<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
				<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 19l-7-7 7-7" />
			</svg>
		</a>
		<h1 class="text-2xl font-bold text-gray-900">Evaluation Results</h1>
	</div>

	{#if loading}
		<div class="text-gray-500">Loading...</div>
	{:else if error}
		<div class="bg-red-50 text-red-700 p-4 rounded-lg">{error}</div>
	{:else if eval_}
		<!-- Header info -->
		<div class="bg-white rounded-lg shadow p-4 mb-6">
			<div class="flex items-center justify-between mb-3">
				<div>
					<h2 class="text-lg font-semibold text-gray-900">
						{eval_.prompt_name}
						<span class="text-gray-400 font-normal">v{eval_.prompt_version}</span>
					</h2>
					<p class="text-sm text-gray-500">{formatDate(eval_.created_at)}</p>
				</div>
				<Badge score={eval_.avg_score} />
			</div>

			<div class="grid grid-cols-2 md:grid-cols-5 gap-4 text-sm">
				<div>
					<span class="text-gray-500">Models:</span>
					<span class="font-medium ml-1">{eval_.models.join(', ')}</span>
				</div>
				<div>
					<span class="text-gray-500">Scorers:</span>
					<span class="font-medium ml-1">{eval_.scorer_names.join(', ')}</span>
				</div>
				<div>
					<span class="text-gray-500">Examples:</span>
					<span class="font-medium ml-1">{eval_.num_examples}</span>
				</div>
				<div>
					<span class="text-gray-500">Duration:</span>
					<span class="font-medium ml-1">{formatDuration(eval_.duration_ms)}</span>
				</div>
				<div>
					<span class="text-gray-500">Cost:</span>
					<span class="font-medium ml-1">{formatCost(eval_.total_cost)}</span>
				</div>
			</div>

			<div class="grid grid-cols-4 gap-4 mt-4 pt-4 border-t border-gray-100">
				<div class="text-center">
					<p class="text-xs text-gray-500">Avg Score</p>
					<p class="text-xl font-bold">{(eval_.avg_score * 100).toFixed(1)}%</p>
				</div>
				<div class="text-center">
					<p class="text-xs text-gray-500">Min</p>
					<p class="text-xl font-bold">{(eval_.min_score * 100).toFixed(1)}%</p>
				</div>
				<div class="text-center">
					<p class="text-xs text-gray-500">Max</p>
					<p class="text-xl font-bold">{(eval_.max_score * 100).toFixed(1)}%</p>
				</div>
				<div class="text-center">
					<p class="text-xs text-gray-500">Pass Rate</p>
					<p class="text-xl font-bold">{(eval_.pass_rate * 100).toFixed(1)}%</p>
				</div>
			</div>
		</div>

		<!-- Results grid -->
		<div class="mb-6">
			<h3 class="text-lg font-semibold text-gray-900 mb-3">Results Grid</h3>
			<EvalGrid
				examples={eval_.examples}
				models={eval_.models}
				scorerNames={eval_.scorer_names}
				on:select={handleExampleSelect}
			/>
		</div>

		<!-- Model comparison -->
		<div class="mb-6">
			<ModelComparison example={selectedExample} models={eval_.models} />
		</div>
	{/if}
</div>
