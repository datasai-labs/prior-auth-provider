import { createTheme } from "@mui/material/styles";

export const theme = createTheme({
  palette: {
    mode: "light",
    primary: { main: "#0B5FAE" },
    background: { default: "#F5F7FA", paper: "#FFFFFF" },
    text: { primary: "#0F172A", secondary: "rgba(15, 23, 42, 0.72)" },
    divider: "rgba(15, 23, 42, 0.12)"
  },
  shape: { borderRadius: 10 },
  typography: {
    fontFamily:
      "ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, Helvetica Neue, Arial, Noto Sans, sans-serif"
  },
  components: {
    MuiAppBar: {
      styleOverrides: {
        root: {
          backgroundColor: "rgba(255,255,255,0.85)",
          color: "#0F172A",
          boxShadow: "none",
          borderBottom: "1px solid rgba(15, 23, 42, 0.12)",
          backdropFilter: "blur(8px)"
        }
      }
    },
    MuiCard: { defaultProps: { variant: "outlined" } },
    MuiButton: { styleOverrides: { root: { textTransform: "none", fontWeight: 600 } } },
    MuiTextField: { defaultProps: { size: "small" } },
    MuiChip: { styleOverrides: { root: { fontWeight: 600 } } }
  }
});
