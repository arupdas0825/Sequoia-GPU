/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  darkMode: ['class', '[data-theme="dark"]'],
  theme: {
    extend: {
      colors: {
        cream: {
          50: '#FFFDFC',
          100: '#FFF9F5',
          200: '#FCF7F2',
          300: '#FDF4F1',
          400: '#F9EFE7',
          500: '#F2EAE5',
        },
        blush: {
          50: '#FDF7F6',
          100: '#FBF0EE',
          200: '#F7D8D5',
          300: '#F3C7C4',
          400: '#EBB8B3',
          500: '#DF9F99',
        },
        rosegold: {
          300: '#E4A49A',
          400: '#D99588',
          500: '#C98272',
          600: '#B96F62',
          700: '#9C5549',
          800: '#7F3E34',
        },
        charcoal: {
          900: '#171717',
          800: '#242424',
          700: '#3D3835',
          600: '#5A524E',
          500: '#8B817B',
          400: '#A89F99',
        },
        softgold: {
          DEFAULT: '#D6A45E',
          400: '#E2BA7B',
          500: '#D6A45E',
          600: '#C08D46',
        },
        // Dark Luxury Studio Palette
        dark: {
          bg: '#121110',
          secondary: '#181614',
          elevated: '#201D1B',
          card: '#24201E',
          higher: '#2B2623',
          black: '#0F0E0D',
          text: '#F7F0EB',
          textSecondary: '#C7BBB4',
          muted: '#91847D',
          champagne: '#D6B08A',
          rosegold: '#A9685D',
        },
        accent: {
          emerald: '#059669',
          amber: '#d97706',
          rose: '#e11d48',
          sky: '#0284c7',
        }
      },
      fontFamily: {
        sans: ['Inter', 'Manrope', 'system-ui', '-apple-system', 'sans-serif'],
        serif: ['"Playfair Display"', '"Cormorant Garamond"', 'Georgia', 'serif'],
        display: ['"Playfair Display"', '"Cormorant Garamond"', 'Georgia', 'serif'],
      },
      boxShadow: {
        'sequoia-sm': '0 4px 15px rgba(60, 40, 30, 0.04)',
        'sequoia-md': '0 10px 35px rgba(60, 40, 30, 0.06)',
        'sequoia-lg': '0 20px 50px rgba(60, 40, 30, 0.08)',
        'sequoia-dark-sm': '0 10px 30px rgba(0, 0, 0, 0.22)',
        'sequoia-dark-md': '0 20px 60px rgba(0, 0, 0, 0.28)',
        'sequoia-dark-lg': '0 30px 80px rgba(0, 0, 0, 0.38)',
        'rosegold': '0 8px 25px rgba(201, 130, 114, 0.25)',
      }
    },
  },
  plugins: [],
}
