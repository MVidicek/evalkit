<script lang="ts">
	import '../app.css';
	import Sidebar from '$lib/components/Sidebar.svelte';
</script>

<div class="flex min-h-screen">
	<Sidebar />
	<main class="flex-1 p-6 overflow-y-auto">
		<slot />
	</main>
</div>
