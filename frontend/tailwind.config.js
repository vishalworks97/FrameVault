/** @type {import('tailwindcss').Config} */
export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        paper: {
          50: "#FAF8F4",
          100: "#F4F0E8",
          200: "#E8E2D6",
          300: "#D6CEC0",
        },
        ink: {
          950: "#0D0E12",
          900: "#14161D",
          800: "#1E212B",
          700: "#2C303D",
          500: "#5D6373",
        },
        vermilion: {
          400: "#F0533C",
          500: "#D9381E",
          600: "#B82B14",
        },
      },
      fontFamily: {
        display: ['"Space Grotesk"', "system-ui", "sans-serif"],
        serif: ['"Instrument Serif"', "Georgia", "serif"],
        sans: ['"DM Sans"', "system-ui", "sans-serif"],
      },
      boxShadow: {
        editorial: "0 18px 45px -15px rgba(13, 14, 18, 0.14)",
        editorialDark: "0 24px 60px -12px rgba(0, 0, 0, 0.65)",
      },
    },
  },
  plugins: [],
};
