<script lang="ts">
	import { scoreLevel } from '$lib/types';

	export let score: number | null = null;
	export let label: string = '';
	export let variant: 'score' | 'status' | 'info' = 'score';

	$: level = score !== null ? scoreLevel(score) : null;
	$: displayText = score !== null ? `${(score * 100).toFixed(0)}%` : label;

	$: classes = (() => {
		if (variant === 'info') return 'bg-blue-100 text-blue-800';
		if (variant === 'status') {
			if (label === 'pass') return 'bg-green-100 text-green-800';
			if (label === 'fail') return 'bg-red-100 text-red-800';
			return 'bg-gray-100 text-gray-800';
		}
		// score variant
		switch (level) {
			case 'high': return 'bg-green-100 text-green-800';
			case 'mid': return 'bg-yellow-100 text-yellow-800';
			case 'low': return 'bg-red-100 text-red-800';
			default: return 'bg-gray-100 text-gray-800';
		}
	})();
</script>

<span class="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium {classes}">
	{displayText}
</span>
