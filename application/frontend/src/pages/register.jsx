
// import { useState } from "react";
// import { Link, useNavigate } from "react-router-dom";
// import api from "../api/api";

// function Register() {
//   const navigate = useNavigate();
//   const [name, setName] = useState("");
//   const [email, setEmail] = useState("");
//   const [password, setPassword] = useState("");
//   const [error, setError] = useState("");
//   const [message, setMessage] = useState("");
//   const [loading, setLoading] = useState(false);

//   const handleRegister = async (e) => {
//     e.preventDefault();
//     setError("");
//     setMessage("");
//     setLoading(true);

//     try {
//       await api.post("/auth/register", {
//         name,
//         email,
//         password,
//       });

//       setMessage("Registration successful! Redirecting to login...");
//       setTimeout(() => navigate("/login"), 1200);
//     } catch (err) {
//       setError(
//         err.response?.data?.detail || "Registration failed. Please try again."
//       );
//     } finally {
//       setLoading(false);
//     }
//   };

//   return (
//     <div className="auth-page">
//       <form className="auth-card" onSubmit={handleRegister}>
//         <h1>Create Account</h1>
//         <p>Register to start using InfraScan.</p>

//         <label>Full name</label>
//         <input
//           value={name}
//           onChange={(e) => setName(e.target.value)}
//           placeholder="Enter your name"
//           required
//         />

//         <label>Email address</label>
//         <input
//           type="email"
//           value={email}
//           onChange={(e) => setEmail(e.target.value)}
//           placeholder="Enter your email"
//           required
//         />

//         <label>Password</label>
//         <input
//           type="password"
//           value={password}
//           onChange={(e) => setPassword(e.target.value)}
//           placeholder="At least 8 characters"
//           minLength={8}
//           maxLength={128}
//           required
//         />

//         {error && <p className="error-message">{error}</p>}
//         {message && <p className="success-message">{message}</p>}

//         <button type="submit" disabled={loading}>
//           {loading ? "Creating account..." : "Create Account"}
//         </button>

//         <p>
//           Already registered? <Link to="/login">Sign in</Link>
//         </p>
//       </form>
//     </div>
//   );
// }

// export default Register;

import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ShieldCheck } from "lucide-react";
import api from "../api/api";

export default function Register() {
  const navigate = useNavigate();
  const [form, setForm] = useState({
    name: "",
    email: "",
    password: "",
  });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  function update(event) {
    setForm({ ...form, [event.target.name]: event.target.value });
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setLoading(true);

    try {
      await api.post("/auth/register", {
        name: form.name.trim(),
        email: form.email.trim().toLowerCase(),
        password: form.password,
      });

      navigate("/login", {
        replace: true,
        state: { message: "Account created. Please sign in." },
      });
    } catch (err) {
      setError(
        err.response?.data?.detail || "Unable to create your account."
      );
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

        <p className="eyebrow">CREATE YOUR ACCOUNT</p>
        <h1>Join InfraScan</h1>
        <p className="muted">
          Create an inspector account to get started.
        </p>

        <form className="form-stack" onSubmit={handleSubmit}>
          <label htmlFor="name">Full name</label>
          <input
            id="name"
            name="name"
            value={form.name}
            onChange={update}
            maxLength={100}
            required
          />

          <label htmlFor="register-email">Email address</label>
          <input
            id="register-email"
            name="email"
            type="email"
            value={form.email}
            onChange={update}
            autoComplete="email"
            required
          />

          <label htmlFor="register-password">Password</label>
          <input
            id="register-password"
            name="password"
            type="password"
            value={form.password}
            onChange={update}
            minLength={8}
            autoComplete="new-password"
            required
          />

          <p className="muted small">
            New accounts are registered with inspector access.
          </p>

          {error && <p className="error-message" role="alert">{error}</p>}

          <button className="primary-button" disabled={loading}>
            {loading ? "Creating account..." : "Create account"}
          </button>
        </form>

        <p className="auth-footer">
          Already registered? <Link to="/login">Sign in</Link>
        </p>
      </section>
    </main>
  );
}
