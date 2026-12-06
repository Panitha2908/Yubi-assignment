/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        navy: {
          950: '#070b16',
          900: '#0b1020',
          800: '#131b31',
          700: '#1c2747',
          600: '#27355e',
        },
      },
    },
  },
  plugins: [],
}
