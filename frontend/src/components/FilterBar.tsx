import { Button, Stack } from "@mui/material";
import type { ReactNode } from "react";

type FilterBarProps = {
  children: ReactNode;
  onReset?: () => void;
};

export function FilterBar({ children, onReset }: FilterBarProps) {
  return (
    <Stack direction={{ xs: "column", md: "row" }} spacing={1.5} sx={{ mb: 2 }}>
      {children}
      {onReset ? (
        <Button variant="text" onClick={onReset}>
          Reset
        </Button>
      ) : null}
    </Stack>
  );
}
