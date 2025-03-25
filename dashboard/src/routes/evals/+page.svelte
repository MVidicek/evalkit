<script lang="ts">
	import { onMount } from 'svelte';
	import { goto } from '$app/navigation';
	import { listEvals } from '$lib/api';
	import { formatDate, formatDuration, formatCost } from '$lib/types';
	import Badge from '$lib/components/Badge.svelte';
	import type { EvalSummary, PaginatedResponse } from '$lib/types';

	let data: PaginatedResponse<EvalSummary> | null = null;
	let loading = true;
	let error = '';
	let currentPage = 1;
	let filterPrompt = '';

	async function loadData() {
		loading = true;
		try {
			data = await listEvals(currentPage, 20, filterPrompt || undefined);
		} catch (e) {
			error = e instanceof Error ? e.message : 'Failed to load evals';
		} finally {
			loading = false;
		}
	}

	onMount(loadData);

	function nextPage() {
		if (data && currentPage * 20 < data.total) {
			currentPage++;
			loadData();
		}
	}

	function prevPage() {
		if (currentPage > 1) {
			currentPage--;
			loadData();
		}
	}
</script>

<svelte:head>
	<title>EvalKit - Evaluations</title>
</svelte:head>

<div class="max-w-6xl">
	<div class="flex items-center justify-between mb-6">
		<h1 class="text-2xl font-bold text-gray-900">Evaluations</h1>
		<input
			type="text"
			placeholder="Filter by prompt name..."
			bind:value={filterPrompt}
			on:input={() => { currentPage = 1; loadData(); }}
			class="px-3 py-2 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
		/>
	</div>

	{#if loading}
		<div class="text-gray-500">Loading...</div>
	{:else if error}
		<div class="bg-red-50 text-red-700 p-4 rounded-lg">{error}</div>
	{:else if data}
		<div class="bg-white rounded-lg shadow">
			<table class="min-w-full divide-y divide-gray-200">
				<thead class="bg-gray-50">
					<tr>
						<th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Prompt</th>
						<th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Models</th>
						<th class="px-4 py-3 text-center text-xs font-medium text-gray-500 uppercase">Score</th>
						<th class="px-4 py-3 text-center text-xs font-medium text-gray-500 uppercase">Status</th>
						<th class="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase">Examples</th>
						<th class="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase">Duration</th>
						<th class="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase">Cost</th>
						<th class="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase">Date</th>
					</tr>
				</thead>
				<tbody class="divide-y divide-gray-200">
					{#each data.items as eval_}
						<tr
							class="cursor-pointer hover:bg-gray-50"
							on:click={() => goto(`/evals/${eval_.id}`)}
						>
							<td class="px-4 py-3">
								<span class="text-sm font-medium text-blue-600">{eval_.prompt_name}</span>
								<span class="text-xs text-gray-400 ml-1">v{eval_.prompt_version}</span>
							</td>
							<td class="px-4 py-3 text-sm text-gray-600">{eval_.models.join(', ')}</td>
							<td class="px-4 py-3 text-center"><Badge score={eval_.avg_score} /></td>
							<td class="px-4 py-3 text-center">
								<Badge label={eval_.avg_score >= 0.5 ? 'pass' : 'fail'} variant="status" />
							</td>
							<td class="px-4 py-3 text-sm text-gray-600 text-right">{eval_.num_examples}</td>
							<td class="px-4 py-3 text-sm text-gray-600 text-right">{formatDuration(eval_.duration_ms)}</td>
							<td class="px-4 py-3 text-sm text-gray-600 text-right">{formatCost(eval_.total_cost)}</td>
							<td class="px-4 py-3 text-sm text-gray-500 text-right">{formatDate(eval_.created_at)}</td>
						</tr>
					{/each}
				</tbody>
			</table>

			<!-- Pagination -->
			{#if data.total > 20}
				<div class="px-4 py-3 border-t border-gray-200 flex items-center justify-between text-sm text-gray-500">
					<span>Showing {(currentPage - 1) * 20 + 1}-{Math.min(currentPage * 20, data.total)} of {data.total}</span>
					<div class="flex gap-2">
						<button
							class="px-3 py-1 rounded border border-gray-300 hover:bg-gray-50 disabled:opacity-50"
							disabled={currentPage === 1}
							on:click={prevPage}
						>Previous</button>
						<button
							class="px-3 py-1 rounded border border-gray-300 hover:bg-gray-50 disabled:opacity-50"
							disabled={currentPage * 20 >= data.total}
							on:click={nextPage}
						>Next</button>
					</div>
				</div>
			{/if}
		</div>
	{/if}
</div>
