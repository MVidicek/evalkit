/** @type {import('tailwindcss').Config} */
export default {
	content: ['./src/**/*.{html,js,svelte,ts}'],
	theme: {
		extend: {
			colors: {
				sidebar: {
					bg: '#1e1e2e',
					hover: '#2a2a3e',
					active: '#313145',
					text: '#cdd6f4',
					muted: '#6c7086',
				},
				score: {
					high: '#a6e3a1',
					mid: '#f9e2af',
					low: '#f38ba8',
				}
			}
		}
	},
	plugins: []
};
