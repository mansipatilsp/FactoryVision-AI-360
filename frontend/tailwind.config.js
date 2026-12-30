/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        obsidian: '#070b14',
        navy: {
          950: '#0a1120',
          900: '#0f172a',
          800: '#162238',
          700: '#20304d',
        },
        industrial: {
          cyan: '#22d3ee',
          blue: '#3b82f6',
          steel: '#94a3b8',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'],
        mono: ['JetBrains Mono', 'ui-monospace', 'SFMono-Regular', 'monospace'],
      },
    },
  },
  plugins: [],
};
