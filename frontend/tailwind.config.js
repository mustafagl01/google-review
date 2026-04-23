module.exports = {
  content: ["./src/**/*.{js,jsx,ts,tsx}"],
  theme: {
    extend: {
      colors: {
        primary: '#003BFF',
        'primary-hover': '#002BCC',
        surface: '#FFFFFF',
        bg: '#FAFAFA',
        danger: '#FF3B30',
        warning: '#FFCC00',
        success: '#34C759',
        'text-primary': '#0A0A0A',
        'text-secondary': '#525252',
        border: '#E5E5E5',
      },
      fontFamily: {
        heading: ['Chivo', 'sans-serif'],
        body: ['IBM Plex Sans', 'sans-serif'],
      },
    },
  },
  plugins: [],
};
