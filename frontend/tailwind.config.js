/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        canvas: "#F7F2EA",
        surface: "#FFFDF9",
        ink: "#1C1B19",
        muted: "#706C66",
        "muted-strong": "#57534E",
        terracotta: {
          DEFAULT: "#C8644B",
          hover: "#AB503C",
        },
        sage: {
          DEFAULT: "#7A8A72",
          soft: "#EEF1EC",
        },
        peach: "#F1D5C5",
        border: "#DED8CF",
        error: "#B83C38",
        success: "#52745B",
      },
      fontFamily: {
        serif: ['"DM Serif Display"', "Georgia", "serif"],
        sans: ['"Inter"', "system-ui", "-apple-system", "sans-serif"],
      },
      borderRadius: {
        card: "12px",
        control: "10px",
      },
      boxShadow: {
        subtle: "0 2px 10px -4px rgba(28, 27, 25, 0.06)",
        sheet: "0 12px 32px -12px rgba(28, 27, 25, 0.14)",
      },
      transitionTimingFunction: {
        editorial: "cubic-bezier(0.22, 1, 0.36, 1)",
      },
    },
  },
  plugins: [],
};
