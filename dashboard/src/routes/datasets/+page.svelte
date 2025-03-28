<script lang="ts">
	import { onMount } from 'svelte';
	import { listDatasets } from '$lib/api';
	import { formatDate } from '$lib/types';
	import type { DatasetSummary } from '$lib/types';

	let datasets: DatasetSummary[] = [];
	let loading = true;
	let error = '';

	onMount(async () => {
		try {
			datasets = await listDatasets();
		} catch (e) {
			error = e instanceof Error ? e.message : 'Failed to load datasets';
		} finally {
			loading = false;
		}
	});
</script>

<svelte:head>
	<title>EvalKit - Datasets</title>
</svelte:head>

<div class="max-w-6xl">
	<div class="flex items-center justify-between mb-6">
		<h1 class="text-2xl font-bold text-gray-900">Datasets</h1>
	</div>

	{#if loading}
		<div class="text-gray-500">Loading...</div>
	{:else if error}
		<div class="bg-red-50 text-red-700 p-4 rounded-lg">{error}</div>
	{:else}
		<div class="bg-white rounded-lg shadow">
			<table class="min-w-full divide-y divide-gray-200">
				<thead class="bg-gray-50">
					<tr>
						<th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Name</th>
						<th class="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase">Rows</th>
						<th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Path</th>
						<th class="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase">Created</th>
					</tr>
				</thead>
				<tbody class="divide-y divide-gray-200">
					{#each datasets as dataset}
						<tr class="hover:bg-gray-50">
							<td class="px-4 py-3 text-sm font-medium text-gray-900">{dataset.name}</td>
							<td class="px-4 py-3 text-sm text-gray-600 text-right">{dataset.row_count}</td>
							<td class="px-4 py-3 text-sm text-gray-500 font-mono text-xs">{dataset.path}</td>
							<td class="px-4 py-3 text-sm text-gray-500 text-right">{formatDate(dataset.created_at)}</td>
						</tr>
					{/each}
					{#if datasets.length === 0}
						<tr>
							<td colspan="4" class="px-4 py-8 text-center text-sm text-gray-500">
								No datasets uploaded. Use the API or SDK to add datasets.
							</td>
						</tr>
					{/if}
				</tbody>
			</table>
		</div>
	{/if}
</div>
