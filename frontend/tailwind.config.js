/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        twinx: {
          bg: '#0B0F14',
          surface: '#151B23',
          surface2: '#1C2430',
          border: '#253041',
          cyan: '#00D1FF',
          lime: '#B6FF00',
          amber: '#FFB020',
          red: '#FF4D4F',
          muted: '#8B9BB0',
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
