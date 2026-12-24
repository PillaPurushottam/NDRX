/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        primary: { 50: "#EAF0F4", 100: "#DCE7ED", 200: "#BFD0DA", 500: "#315F7D", 600: "#315F7D", 700: "#274E68" },
        success: { 50: "#E7F4F0", 100: "#D7EEE7", 500: "#16806B", 600: "#16806B", 700: "#116653" },
        warning: { 50: "#FFF5DF", 100: "#FCECCB", 500: "#C58A25", 700: "#9A6816" },
        danger: { 50: "#FCEEEE", 100: "#F6DDDD", 500: "#B74747", 700: "#963737" },
      },
      borderRadius: { card: "9px" },
      boxShadow: { soft: "0 2px 8px rgba(23,43,58,.04)" },
    },
  },
  plugins: [],
}
