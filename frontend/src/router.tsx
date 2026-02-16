import { lazy, Suspense } from "react";
import { Navigate, createBrowserRouter } from "react-router-dom";

import { AppShell } from "./app/App";
import { LoadingSkeleton } from "./components/States";

const UploadPage = lazy(() => import("./pages/Upload"));

export const router = createBrowserRouter([
  {
    path: "/",
    element: <AppShell />,
    children: [
      {
        index: true,
        element: (
          <Suspense fallback={<LoadingSkeleton />}>
            <UploadPage />
          </Suspense>
        )
      },
      { path: "*", element: <Navigate to="/" replace /> }
    ]
  }
]);
