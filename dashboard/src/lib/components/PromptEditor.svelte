<script lang="ts">
	export let value = '';
	export let readonly = false;
	export let placeholder = 'Enter your prompt template...';

	// Highlight {variable} placeholders in the display
	// Escape HTML entities first to prevent XSS, then apply highlighting
	function escapeHtml(text: string): string {
		return text
			.replace(/&/g, '&amp;')
			.replace(/</g, '&lt;')
			.replace(/>/g, '&gt;')
			.replace(/"/g, '&quot;');
	}
	$: highlighted = escapeHtml(value).replace(
		/\{(\w+)\}/g,
		'<span class="text-blue-600 font-semibold">{$1}</span>'
	);

	$: variables = [...new Set(value.match(/\{(\w+)\}/g)?.map(v => v.slice(1, -1)) || [])];
</script>

<div class="space-y-2">
	<div class="relative">
		{#if readonly}
			<div
				class="w-full min-h-[120px] p-3 bg-gray-50 border border-gray-200 rounded-lg font-mono text-sm whitespace-pre-wrap"
			>
				{@html highlighted}
			</div>
		{:else}
			<textarea
				bind:value
				{placeholder}
				class="w-full min-h-[120px] p-3 bg-white border border-gray-300 rounded-lg font-mono text-sm
					focus:ring-2 focus:ring-blue-500 focus:border-blue-500 resize-y"
				spellcheck="false"
			/>
		{/if}
	</div>

	{#if variables.length > 0}
		<div class="flex items-center gap-2 text-xs text-gray-500">
			<span>Variables:</span>
			{#each variables as v}
				<span class="px-1.5 py-0.5 bg-blue-50 text-blue-700 rounded font-mono">{v}</span>
			{/each}
		</div>
	{/if}
</div>
