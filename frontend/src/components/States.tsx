import { Alert, Box, Button, CircularProgress, Skeleton, Stack, Typography } from "@mui/material";

export function LoadingState({ message = "Loading..." }: { message?: string }) {
  return (
    <Stack direction="row" spacing={1.5} alignItems="center" sx={{ py: 2 }}>
      <CircularProgress size={20} />
      <Typography variant="body2">{message}</Typography>
    </Stack>
  );
}

export function LoadingSkeleton() {
  return (
    <Stack spacing={1.5}>
      <Skeleton variant="rounded" height={72} />
      <Skeleton variant="rounded" height={72} />
      <Skeleton variant="rounded" height={300} />
    </Stack>
  );
}

export function EmptyState({ title, description }: { title: string; description: string }) {
  return (
    <Box sx={{ py: 5 }}>
      <Typography variant="h6">{title}</Typography>
      <Typography variant="body2" color="text.secondary">
        {description}
      </Typography>
    </Box>
  );
}

export function ErrorState({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <Alert
      severity="error"
      action={
        onRetry ? (
          <Button size="small" color="inherit" onClick={onRetry}>
            Retry
          </Button>
        ) : undefined
      }
    >
      {message}
    </Alert>
  );
}
