<script lang="ts">
	import { onMount } from 'svelte';
	import { listPrompts } from '$lib/api';
	import { formatDate } from '$lib/types';
	import type { PromptSummary } from '$lib/types';

	let prompts: PromptSummary[] = [];
	let loading = true;
	let error = '';

	onMount(async () => {
		try {
			prompts = await listPrompts();
		} catch (e) {
			error = e instanceof Error ? e.message : 'Failed to load prompts';
		} finally {
			loading = false;
		}
	});
</script>

<svelte:head>
	<title>EvalKit - Prompts</title>
</svelte:head>

<div class="max-w-6xl">
	<div class="flex items-center justify-between mb-6">
		<h1 class="text-2xl font-bold text-gray-900">Prompt Library</h1>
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
						<th class="px-4 py-3 text-center text-xs font-medium text-gray-500 uppercase">Latest Version</th>
						<th class="px-4 py-3 text-center text-xs font-medium text-gray-500 uppercase">Versions</th>
						<th class="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase">Created</th>
					</tr>
				</thead>
				<tbody class="divide-y divide-gray-200">
					{#each prompts as prompt}
						<tr class="hover:bg-gray-50">
							<td class="px-4 py-3">
								<a href="/prompts/{encodeURIComponent(prompt.name)}" class="text-sm font-medium text-blue-600 hover:text-blue-800">
									{prompt.name}
								</a>
							</td>
							<td class="px-4 py-3 text-center text-sm text-gray-600">v{prompt.latest_version}</td>
							<td class="px-4 py-3 text-center text-sm text-gray-600">{prompt.version_count}</td>
							<td class="px-4 py-3 text-right text-sm text-gray-500">{formatDate(prompt.created_at)}</td>
						</tr>
					{/each}
					{#if prompts.length === 0}
						<tr>
							<td colspan="4" class="px-4 py-8 text-center text-sm text-gray-500">
								No prompts registered. Use the SDK to create prompts.
							</td>
						</tr>
					{/if}
				</tbody>
			</table>
		</div>
	{/if}
</div>
