/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./templates/**/*.html",
    "./static/js/**/*.js",
  ],
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        accent: "var(--color-accent, #F59E0B)",
      },
    },
  },
  plugins: [],
};
