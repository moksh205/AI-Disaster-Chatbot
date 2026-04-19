export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["Inter", "ui-sans-serif", "system-ui", "sans-serif"],
      },
      boxShadow: {
        emergency: "0 0 40px rgba(239, 68, 68, 0.55)",
      },
      animation: {
        pulseAlert: "pulseAlert 1.4s ease-in-out infinite",
      },
      keyframes: {
        pulseAlert: {
          "0%, 100%": { boxShadow: "0 0 18px rgba(239, 68, 68, 0.35)" },
          "50%": { boxShadow: "0 0 42px rgba(239, 68, 68, 0.75)" },
        },
      },
    },
  },
  plugins: [],
};
