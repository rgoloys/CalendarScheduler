/** @type {import('tailwindcss').Config} */
export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        canvas: "#EFF6FF",
        skycard: "#B8E6FE",
        slateflow: "#90A1B9",
        ink: "#1E293B",
      },
      boxShadow: {
        soft: "0 16px 45px rgba(15, 23, 42, 0.08)",
      },
    },
  },
  plugins: [],
};

