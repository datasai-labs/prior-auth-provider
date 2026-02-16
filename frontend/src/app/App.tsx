import { Box, CssBaseline } from "@mui/material";
import { Outlet } from "react-router-dom";

export function AppShell() {
  return (
    <Box sx={{ minHeight: "100vh", backgroundColor: "#f5f7f9", fontFamily: '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif' }}>
      <CssBaseline />
      <Outlet />
    </Box>
  );
}
