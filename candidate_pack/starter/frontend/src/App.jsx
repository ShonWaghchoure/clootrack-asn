import { lazy, Suspense } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import Layout from "./components/Layout.jsx";
import { LoadingBlock } from "./components/ui.jsx";

const Overview = lazy(() => import("./pages/Overview.jsx"));
const Themes = lazy(() => import("./pages/Themes.jsx"));
const Reviews = lazy(() => import("./pages/Reviews.jsx"));
const Trends = lazy(() => import("./pages/Trends.jsx"));
const ImportPage = lazy(() => import("./pages/Import.jsx"));

export default function App() {
  return (
    <Suspense fallback={<LoadingBlock />}>
      <Routes>
        <Route element={<Layout />}>
          <Route index element={<Overview />} />
          <Route path="themes" element={<Themes />} />
          <Route path="reviews" element={<Reviews />} />
          <Route path="trends" element={<Trends />} />
          <Route path="import" element={<ImportPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    </Suspense>
  );
}
