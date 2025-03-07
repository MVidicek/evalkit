<script lang="ts">
	import { onMount } from 'svelte';
	import { page } from '$app/stores';
	import { getPromptVersions } from '$lib/api';
	import { formatDate } from '$lib/types';
	import PromptEditor from '$lib/components/PromptEditor.svelte';
	import DiffView from '$lib/components/DiffView.svelte';
	import type { PromptVersion } from '$lib/types';

	let versions: PromptVersion[] = [];
	let loading = true;
	let error = '';
	let selectedIdx = 0;
	let showDiff = false;

	$: promptName = $page.params.id;

	onMount(async () => {
		try {
			versions = await getPromptVersions(promptName);
		} catch (e) {
			error = e instanceof Error ? e.message : 'Failed to load prompt';
		} finally {
			loading = false;
		}
	});

	$: current = versions[selectedIdx] ?? null;
	$: previous = versions[selectedIdx + 1] ?? null;
</script>

<svelte:head>
	<title>EvalKit - {promptName}</title>
</svelte:head>

<div class="max-w-6xl">
	<div class="flex items-center gap-3 mb-6">
		<a href="/prompts" class="text-gray-400 hover:text-gray-600">
			<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
				<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 19l-7-7 7-7" />
			</svg>
		</a>
		<h1 class="text-2xl font-bold text-gray-900">{promptName}</h1>
	</div>

	{#if loading}
		<div class="text-gray-500">Loading...</div>
	{:else if error}
		<div class="bg-red-50 text-red-700 p-4 rounded-lg">{error}</div>
	{:else if current}
		<div class="grid grid-cols-3 gap-6">
			<!-- Current prompt template -->
			<div class="col-span-2 space-y-4">
				<div class="bg-white rounded-lg shadow p-4">
					<div class="flex items-center justify-between mb-3">
						<h2 class="text-lg font-semibold text-gray-900">
							v{current.version}
							<span class="text-sm text-gray-400 font-normal ml-2">{current.content_hash}</span>
						</h2>
						{#if previous}
							<button
								class="text-sm text-blue-600 hover:text-blue-800"
								on:click={() => showDiff = !showDiff}
							>
								{showDiff ? 'Hide diff' : 'Show diff'}
							</button>
						{/if}
					</div>

					{#if showDiff && previous}
						<DiffView
							oldText={previous.template}
							newText={current.template}
							oldLabel="v{previous.version}"
							newLabel="v{current.version}"
						/>
					{:else}
						<PromptEditor value={current.template} readonly />
					{/if}
				</div>
			</div>

			<!-- Version timeline -->
			<div class="space-y-4">
				<div class="bg-white rounded-lg shadow p-4">
					<h2 class="text-lg font-semibold text-gray-900 mb-3">Version History</h2>
					<div class="space-y-2">
						{#each versions as version, idx}
							<button
								class="w-full text-left px-3 py-2 rounded-lg text-sm transition-colors
									{idx === selectedIdx
										? 'bg-blue-50 border border-blue-200 text-blue-800'
										: 'hover:bg-gray-50 text-gray-700'}"
								on:click={() => { selectedIdx = idx; showDiff = false; }}
							>
								<div class="font-medium">v{version.version}</div>
								<div class="text-xs text-gray-400">{formatDate(version.created_at)}</div>
								<div class="text-xs text-gray-400 font-mono">{version.content_hash}</div>
							</button>
						{/each}
					</div>
				</div>
			</div>
		</div>
	{/if}
</div>
