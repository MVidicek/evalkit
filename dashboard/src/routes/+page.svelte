<script lang="ts">
	import { onMount } from 'svelte';
	import { getStats, listEvals } from '$lib/api';
	import { formatDate, formatCost } from '$lib/types';
	import Badge from '$lib/components/Badge.svelte';
	import ScoreChart from '$lib/components/ScoreChart.svelte';
	import type { DashboardStats, EvalSummary } from '$lib/types';

	let stats: DashboardStats | null = null;
	let recentEvals: EvalSummary[] = [];
	let loading = true;
	let error = '';

	onMount(async () => {
		try {
			const [s, evalsRes] = await Promise.all([
				getStats(),
				listEvals(1, 10)
			]);
			stats = s;
			recentEvals = evalsRes.items;
		} catch (e) {
			error = e instanceof Error ? e.message : 'Failed to load data';
		} finally {
			loading = false;
		}
	});
</script>

<svelte:head>
	<title>EvalKit - Overview</title>
</svelte:head>

<div class="max-w-6xl">
	<h1 class="text-2xl font-bold text-gray-900 mb-6">Overview</h1>

	{#if loading}
		<div class="text-gray-500">Loading...</div>
	{:else if error}
		<div class="bg-red-50 text-red-700 p-4 rounded-lg">{error}</div>
	{:else}
		<!-- Stats cards -->
		<div class="grid grid-cols-1 md:grid-cols-4 gap-4 mb-8">
			<div class="bg-white rounded-lg shadow p-4">
				<p class="text-sm text-gray-500">Total Runs</p>
				<p class="text-2xl font-bold text-gray-900">{stats?.total_runs ?? 0}</p>
			</div>
			<div class="bg-white rounded-lg shadow p-4">
				<p class="text-sm text-gray-500">Avg Score</p>
				<p class="text-2xl font-bold text-gray-900">
					{stats?.avg_score ? `${(stats.avg_score * 100).toFixed(1)}%` : '-'}
				</p>
			</div>
			<div class="bg-white rounded-lg shadow p-4">
				<p class="text-sm text-gray-500">Total Examples</p>
				<p class="text-2xl font-bold text-gray-900">{stats?.total_examples ?? 0}</p>
			</div>
			<div class="bg-white rounded-lg shadow p-4">
				<p class="text-sm text-gray-500">Total Cost</p>
				<p class="text-2xl font-bold text-gray-900">{formatCost(stats?.total_cost ?? 0)}</p>
			</div>
		</div>

		{#if stats?.most_tested_prompt}
			<p class="text-sm text-gray-500 mb-6">
				Most tested prompt: <span class="font-medium text-gray-700">{stats.most_tested_prompt}</span>
			</p>
		{/if}

		<!-- Score trend chart -->
		{#if recentEvals.length > 1}
			<div class="bg-white rounded-lg shadow p-4 mb-8">
				<h2 class="text-lg font-semibold text-gray-900 mb-4">Score Trend</h2>
				<ScoreChart evals={recentEvals} />
			</div>
		{/if}

		<!-- Recent evals table -->
		<div class="bg-white rounded-lg shadow">
			<div class="px-4 py-3 border-b border-gray-200">
				<h2 class="text-lg font-semibold text-gray-900">Recent Evaluations</h2>
			</div>
			<table class="min-w-full divide-y divide-gray-200">
				<thead class="bg-gray-50">
					<tr>
						<th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Prompt</th>
						<th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Models</th>
						<th class="px-4 py-3 text-center text-xs font-medium text-gray-500 uppercase">Score</th>
						<th class="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase">Date</th>
					</tr>
				</thead>
				<tbody class="divide-y divide-gray-200">
					{#each recentEvals as eval_}
						<tr class="hover:bg-gray-50">
							<td class="px-4 py-3">
								<a href="/evals/{eval_.id}" class="text-sm font-medium text-blue-600 hover:text-blue-800">
									{eval_.prompt_name}
									<span class="text-gray-400">v{eval_.prompt_version}</span>
								</a>
							</td>
							<td class="px-4 py-3 text-sm text-gray-600">
								{eval_.models.join(', ')}
							</td>
							<td class="px-4 py-3 text-center">
								<Badge score={eval_.avg_score} />
							</td>
							<td class="px-4 py-3 text-sm text-gray-500 text-right">
								{formatDate(eval_.created_at)}
							</td>
						</tr>
					{/each}
					{#if recentEvals.length === 0}
						<tr>
							<td colspan="4" class="px-4 py-8 text-center text-sm text-gray-500">
								No evaluations yet. Run your first eval with the SDK.
							</td>
						</tr>
					{/if}
				</tbody>
			</table>
		</div>
	{/if}
</div>
