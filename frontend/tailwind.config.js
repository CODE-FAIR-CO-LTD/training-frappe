import frappeUIPreset, { content as frappeUIContent } from 'frappe-ui/tailwind'

/** @type {import('tailwindcss').Config} */
export default {
	presets: [frappeUIPreset],
	// Tailwind v3 does not merge `content` from presets, so frappe-ui's own source globs must
	// be listed here as well — otherwise its components render without styles.
	content: ['./index.html', './src/**/*.{vue,ts}', ...frappeUIContent],
}
