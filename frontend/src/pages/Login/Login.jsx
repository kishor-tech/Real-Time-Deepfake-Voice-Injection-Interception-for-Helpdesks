
import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  ShieldCheck,
  Mail,
  Lock,
  Eye,
  EyeOff,
  ArrowRight,
  AlertCircle,
  Headphones
} from "lucide-react";

import "./Login.css";

const Login = () => {
  const navigate = useNavigate();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [rememberMe, setRememberMe] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleLogin = (e) => {
    e.preventDefault();
    setError("");

    if (!email.trim() || !password.trim()) {
      setError("Please enter your email and password.");
      return;
    }

    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) {
      setError("Please enter a valid email address.");
      return;
    }

    setLoading(true);

    const normalizedEmail = email.trim().toLowerCase();

    
    const AGENT_EMAIL = "agent@voiceguard.ai";
    const AGENT_PASSWORD = "Agent@123";

    if (
      normalizedEmail === AGENT_EMAIL &&
      password === AGENT_PASSWORD
    ) {
      const session = {
        name: "VoiceGuard Agent",
        email: normalizedEmail,
        role: "agent"
      };

      localStorage.setItem(
        "voiceguard_demo_session",
        JSON.stringify(session)
      );

      navigate("/agentdashboard");
      return;
    }

   
    const savedUsers = JSON.parse(
      localStorage.getItem("voiceguard_demo_users") || "[]"
    );

    const customer = savedUsers.find(
      (user) =>
        user.email?.toLowerCase() === normalizedEmail &&
        user.password === password &&
        user.role === "customer"
    );

    if (!customer) {
      setLoading(false);
      setError("Invalid email or password. Please try again.");
      return;
    }

    const session = {
      name: customer.name,
      email: customer.email,
      role: "customer"
    };

    localStorage.setItem(
      "voiceguard_demo_session",
      JSON.stringify(session)
    );

    navigate("/");
  };

  return (
    <div className="vg-login-page">

      <div className="vg-login-glow vg-login-glow-one"></div>
      <div className="vg-login-glow vg-login-glow-two"></div>

      <div className="vg-login-container">
        <Link to="/" className="vg-auth-home-btn">
  <span>←</span> Home
</Link>

        <Link to="/" className="vg-login-brand">
          <div className="vg-login-brand-icon">
            <ShieldCheck size={30} />
          </div>

          <h1>
            VoiceGuard <span>AI</span>
          </h1>

          <p>Intelligent Voice Security Platform</p>
        </Link>

        
        <div className="vg-login-card">

          <div className="vg-login-heading">
            <div className="vg-login-heading-icon">
              <Headphones size={21} />
            </div>

            <h2>Welcome Back</h2>

            <p>
              Sign in to access your VoiceGuard AI workspace.
            </p>
          </div>

          <form onSubmit={handleLogin}>

            <label className="vg-login-label" htmlFor="login-email">
              Email Address
            </label>

            <div className="vg-login-input">
              <Mail size={19} />

              <input
                id="login-email"
                type="email"
                placeholder="Enter your email address"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                autoComplete="username"
              />
            </div>

            {/* PASSWORD */}
            <label className="vg-login-label" htmlFor="login-password">
              Password
            </label>

            <div className="vg-login-input">
              <Lock size={19} />

              <input
                id="login-password"
                type={showPassword ? "text" : "password"}
                placeholder="Enter your password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                autoComplete="current-password"
              />

              <button
                type="button"
                className="vg-login-eye"
                onClick={() => setShowPassword(!showPassword)}
                aria-label={
                  showPassword ? "Hide password" : "Show password"
                }
              >
                {showPassword ? (
                  <EyeOff size={19} />
                ) : (
                  <Eye size={19} />
                )}
              </button>
            </div>

           
            <div className="vg-login-options">
              <label className="vg-login-remember">
                <input
                  type="checkbox"
                  checked={rememberMe}
                  onChange={(e) => setRememberMe(e.target.checked)}
                />
                Remember me
              </label>

              <span className="vg-login-forgot">
                Forgot password?
              </span>
            </div>

            {error && (
              <div className="vg-login-error">
                <AlertCircle size={17} />
                <span>{error}</span>
              </div>
            )}

          
            <button
              type="submit"
              className="vg-login-button"
              disabled={loading}
            >
              {loading ? "Signing In..." : "Sign In"}
              {!loading && <ArrowRight size={19} />}
            </button>

          </form>

        
          <div className="vg-login-divider">
            <span>OR</span>
          </div>

        
          <p className="vg-login-register">
            Don't have an account?
            <Link to="/register"> Create Account</Link>
          </p>

        </div>

        
        <p className="vg-login-footer">
          © {new Date().getFullYear()} VoiceGuard AI. All rights reserved.
        </p>

      </div>
    </div>
  );
};

export default Login;
