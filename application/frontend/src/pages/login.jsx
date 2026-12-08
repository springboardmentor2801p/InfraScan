
// import { useState } from "react";
// import { Link, useNavigate, useLocation } from "react-router-dom";
// import { ShieldCheck, Mail, Lock, ArrowRight } from "lucide-react";
// import api from "../api/api";

// export default function Login() {
//   const navigate = useNavigate();
//   const location = useLocation();

//   const [email, setEmail] = useState("");
//   const [password, setPassword] = useState("");
//   const [error, setError] = useState("");
//   const [loading, setLoading] = useState(false);

//   async function handleLogin(event) {
//     event.preventDefault();
//     setError("");
//     setLoading(true);

//     try {
//       const formData = new URLSearchParams();
//       formData.append("username", email.trim());
//       formData.append("password", password);

//       const response = await api.post("/auth/login", formData);

//       const token = response.data.access_token;

//       if (!token) {
//         throw new Error("The server did not return an access token.");
//       }

//       // Fetch the authenticated user's actual role.
//       const userResponse = await api.get("/auth/me", {
//         headers: {
//           Authorization: `Bearer ${token}`,
//         },
//       });

//       const user = userResponse.data;
//       const actualRole = String(user.role || "")
//         .trim()
//         .toLowerCase();

//       if (!actualRole) {
//         throw new Error("Unable to determine your account role.");
//       }

//       // Save credentials only after user details are verified.
//       localStorage.setItem("infrascan_token", token);
//       localStorage.setItem("infrascan_role", actualRole);

//       if (actualRole === "admin") {
//         navigate("/admin/dashboard", { replace: true });
//       } else {
//         navigate("/dashboard", { replace: true });
//       }
//     } catch (err) {
//       localStorage.removeItem("infrascan_token");
//       localStorage.removeItem("infrascan_role");

//       setError(
//         err.response?.data?.detail ||
//           err.message ||
//           "Login failed. Check your email and password."
//       );
//     } finally {
//       setLoading(false);
//     }
//   }

//   return (
//     <main className="auth-page">
//       <section className="auth-card">
//         <div className="brand">
//           <ShieldCheck size={30} />
//           <span>InfraScan</span>
//         </div>

//         <p className="eyebrow">INFRASTRUCTURE INTELLIGENCE</p>
//         <h1>Welcome back</h1>
//         <p className="muted">
//           Sign in to manage infrastructure inspections.
//         </p>

//         {location.state?.message && (
//           <p className="success-message" role="status">
//             {location.state.message}
//           </p>
//         )}

//         <form className="form-stack" onSubmit={handleLogin}>
//           <label htmlFor="email">Email address</label>
//           <div className="input-with-icon">
//             <Mail size={18} />
//             <input
//               id="email"
//               type="email"
//               value={email}
//               onChange={(e) => setEmail(e.target.value)}
//               autoComplete="email"
//               placeholder="you@example.com"
//               required
//             />
//           </div>

//           <label htmlFor="password">Password</label>
//           <div className="input-with-icon">
//             <Lock size={18} />
//             <input
//               id="password"
//               type="password"
//               value={password}
//               onChange={(e) => setPassword(e.target.value)}
//               autoComplete="current-password"
//               placeholder="Enter your password"
//               required
//             />
//           </div>

//           {error && (
//             <p className="error-message" role="alert">
//               {error}
//             </p>
//           )}

//           <button
//             type="submit"
//             className="primary-button"
//             disabled={loading}
//           >
//             {loading ? "Signing in..." : "Sign in"}
//             {!loading && <ArrowRight size={18} />}
//           </button>
//         </form>

//         <p className="auth-footer">
//           Don't have an account?{" "}
//           <Link to="/register">Create an account</Link>
//         </p>
//       </section>
//     </main>
//   );
// }

import { useState } from "react";
import { Link, useNavigate, useLocation } from "react-router-dom";
import { ShieldCheck, Mail, Lock, ArrowRight } from "lucide-react";
import api, { getApiErrorMessage } from "../api/api";

export default function Login() {
  const navigate = useNavigate();
  const location = useLocation();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleLogin(event) {
    event.preventDefault();

    if (loading) return;

    setError("");
    setLoading(true);

    try {
      // Step 1: Send login credentials.
      const formData = new URLSearchParams();
      formData.append("username", email.trim());
      formData.append("password", password);

      const response = await api.post("/auth/login", formData, {
        headers: {
          "Content-Type": "application/x-www-form-urlencoded",
        },
      });

      const token = response.data?.access_token;

      if (!token) {
        throw new Error("The server did not return an access token.");
      }

      // Step 2: Verify the logged-in user.
      const userResponse = await api.get("/auth/me", {
        headers: {
          Authorization: `Bearer ${token}`,
        },
      });

      const user = userResponse.data;
      const actualRole = String(user?.role || "")
        .trim()
        .toLowerCase();

      if (!actualRole) {
        throw new Error("Unable to determine your account role.");
      }

      // Step 3: Save the token and role.
      localStorage.setItem("infrascan_token", token);
      localStorage.setItem("infrascan_role", actualRole);
      localStorage.setItem("infrascan_permissions", JSON.stringify(user.permissions || []));

      // Step 4: Redirect ALL roles to the main dashboard.
      navigate("/dashboard", { replace: true });
    } catch (err) {
      localStorage.removeItem("infrascan_token");
      localStorage.removeItem("infrascan_role");
      localStorage.removeItem("infrascan_permissions");

      setError(getApiErrorMessage(err, "Login failed. Check your details and try again."));
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="auth-page">
      <section className="auth-card">
        <div className="brand">
          <ShieldCheck size={30} />
          <span>InfraScan</span>
        </div>

        <p className="eyebrow">INFRASTRUCTURE INTELLIGENCE</p>

        <h1>Welcome back</h1>

        <p className="muted">
          Sign in to manage infrastructure inspections.
        </p>

        {location.state?.message && (
          <p className="success-message" role="status">
            {location.state.message}
          </p>
        )}

        <form className="form-stack" onSubmit={handleLogin}>
          <label htmlFor="email">Email address</label>

          <div className="input-with-icon">
            <Mail size={18} />

            <input
              id="email"
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              autoComplete="email"
              autoCapitalize="none"
              spellCheck="false"
              placeholder="you@example.com"
              required
            />
          </div>

          <label htmlFor="password">Password</label>

          <div className="input-with-icon">
            <Lock size={18} />

            <input
              id="password"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete="current-password"
              placeholder="Enter your password"
              required
            />
          </div>

          {error && (
            <p className="error-message" role="alert">
              {error}
            </p>
          )}

          <button
            type="submit"
            className="primary-button"
            disabled={loading}
          >
            {loading ? "Signing in..." : "Sign in"}
            {!loading && <ArrowRight size={18} />}
          </button>
        </form>

        <p className="auth-footer">
          Don't have an account?{" "}
          <Link to="/register">Create an account</Link>
        </p>
      </section>
    </main>
  );
}
