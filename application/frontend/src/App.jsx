
// import {
//   BrowserRouter,
//   Routes,
//   Route,
//   Navigate,
// } from "react-router-dom";

// import Login from "./pages/login";
// import Register from "./pages/register";
// import Dashboard from "./pages/dashboard";
// import Assets from "./pages/assets";
// import ImageUpload from "./pages/imageupload";
// import History from "./pages/history";

// import "./index.css";

// export default function App() {
//   return (
//     <BrowserRouter>
//       <Routes>
//         <Route
//           path="/"
//           element={<Navigate to="/login" replace />}
//         />

//         <Route path="/login" element={<Login />} />
//         <Route path="/register" element={<Register />} />

//         <Route path="/dashboard" element={<Dashboard />} />
//         <Route path="/assets" element={<Assets />} />
//         <Route path="/image-upload" element={<ImageUpload />} />
//         <Route path="/history" element={<History />} />

//         <Route
//           path="*"
//           element={<Navigate to="/login" replace />}
//         />
//       </Routes>
//     </BrowserRouter>
//   );
// }

import { lazy, Suspense, useEffect, useState } from "react";
import {
  BrowserRouter,
  Routes,
  Route,
  Navigate,
  Link,
} from "react-router-dom";

import { hasPermission } from "./auth/permissions";
import api from "./api/api";

const Login = lazy(() => import("./pages/login"));
const Register = lazy(() => import("./pages/register"));
const Dashboard = lazy(() => import("./pages/dashboard"));
const Assets = lazy(() => import("./pages/assets"));
const ImageUpload = lazy(() => import("./pages/imageupload"));
const History = lazy(() => import("./pages/history"));
const InspectionComparison = lazy(() => import("./pages/comparison"));
const DamageMap = lazy(() => import("./pages/mapping"));
const Maintenance = lazy(() => import("./pages/maintenance"));
const DamageAnalytics = lazy(() => import("./pages/analytics"));
const AdminUsers = lazy(() => import("./pages/adminUsers"));
const Assignments = lazy(() => import("./pages/assignments"));
const EngineeringReview = lazy(() => import("./pages/engineeringReview"));

function Protected({ permission, children }) {
  if (!localStorage.getItem("infrascan_token")) return <Navigate to="/login" replace />;
  if (localStorage.getItem("infrascan_permissions") === null) return <Navigate to="/login" replace />;
  if (!hasPermission(permission)) {
    return <AccessDenied />;
  }
  return children;
}

function ProtectedAny({ permissions, children }) {
  if (!localStorage.getItem("infrascan_token")) return <Navigate to="/login" replace />;
  if (localStorage.getItem("infrascan_permissions") === null) return <Navigate to="/login" replace />;
  if (!permissions.some(hasPermission)) return <AccessDenied />;
  return children;
}

function AccessDenied() {
  return (
    <main role="alert" style={{ maxWidth: 620, margin: "12vh auto", padding: 32, background: "#fff", borderRadius: 16 }}>
      <p className="eyebrow">HTTP 403</p>
      <h1>Access denied</h1>
      <p className="muted">Your role does not have permission to open this page.</p>
      <Link className="primary-button" to="/dashboard">Return to dashboard</Link>
    </main>
  );
}

import "./index.css";

export default function App() {
  const [permissionsReady, setPermissionsReady] = useState(false);

  useEffect(() => {
    async function refreshPermissions() {
      const token = localStorage.getItem("infrascan_token");
      if (!token) {
        setPermissionsReady(true);
        return;
      }

      try {
        const response = await api.get("/auth/me");
        localStorage.setItem("infrascan_role", response.data.role || "");
        localStorage.setItem("infrascan_permissions", JSON.stringify(response.data.permissions || []));
      } catch (error) {
        if (error.response?.status === 401) {
          ["infrascan_token", "infrascan_role", "infrascan_permissions"].forEach((key) => localStorage.removeItem(key));
        }
      } finally {
        setPermissionsReady(true);
      }
    }

    refreshPermissions();
  }, []);

  if (!permissionsReady) return <main className="page-loading" role="status">Checking access…</main>;

  return (
    <BrowserRouter>
      <Suspense fallback={<main className="page-loading" role="status">Loading page…</main>}>
      <Routes>
        {/* Default route */}
        <Route
          path="/"
          element={<Navigate to="/login" replace />}
        />

        {/* Authentication */}
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />

        {/* Main dashboard for all roles */}
        <Route path="/dashboard" element={<Protected permission="dashboard.view"><Dashboard /></Protected>} />

        {/* Infrastructure management */}
        <Route path="/assets" element={<Protected permission="assets.view"><Assets /></Protected>} />
        <Route path="/image-upload" element={<Protected permission="images.upload"><ImageUpload /></Protected>} />
        <Route path="/history" element={<Protected permission="inspections.view"><History /></Protected>} />
        <Route path="/comparison" element={<Protected permission="inspections.view"><InspectionComparison /></Protected>} />
        <Route path="/mapping" element={<Protected permission="mapping.view"><DamageMap /></Protected>} />
        <Route path="/maintenance" element={<Protected permission="maintenance.view"><Maintenance /></Protected>} />
        <Route path="/analytics" element={<Protected permission="analytics.view"><DamageAnalytics /></Protected>} />
        <Route path="/milestones" element={<Navigate to="/dashboard" replace />} />
        <Route path="/admin/users" element={<Protected permission="users.view"><AdminUsers /></Protected>} />
        <Route path="/assignments" element={<ProtectedAny permissions={["inspections.assign", "assignments.view_assigned"]}><Assignments /></ProtectedAny>} />
        <Route path="/engineering-review" element={<Protected permission="engineering_review.view"><EngineeringReview /></Protected>} />

        {/* Keep this route for future admin dashboard development */}
        <Route
          path="/admin/dashboard"
          element={<Navigate to="/dashboard" replace />}
        />

        {/* Unknown routes */}
        <Route
          path="*"
          element={<Navigate to="/login" replace />}
        />
      </Routes>
      </Suspense>
    </BrowserRouter>
  );
}
