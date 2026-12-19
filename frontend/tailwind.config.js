/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx,css}",
  ],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        bg: {
          primary: '#0a0a0b',
          secondary: '#131314',
          tertiary: '#1a1a1b',
        },
        fg: {
          primary: '#fafafa',
          secondary: '#d4d4d8',
          muted: '#71717a',
        },
        border: {
          primary: '#27272a',
          secondary: '#3f3f46',
        },
        accent: {
          primary: '#22c55e',
          primaryHover: '#16a34a',
          warning: '#f59e0b',
          danger: '#ef4444',
          info: '#3b82f6',
        },
        role: {
          admin: '#ef4444',
          manager: '#f59e0b',
          member: '#3b82f6',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'],
        mono: ['JetBrains Mono', 'Fira Code', 'monospace'],
      },
      spacing: {
        '18': '4.5rem',
        '88': '22rem',
      },
      boxShadow: {
        'card': '0 1px 3px 0 rgb(0 0 0 / 0.3), 0 1px 2px -1px rgb(0 0 0 / 0.3)',
        'card-hover': '0 4px 6px -1px rgb(0 0 0 / 0.4), 0 2px 4px -2px rgb(0 0 0 / 0.3)',
      },
    },
  },
  plugins: [],
}