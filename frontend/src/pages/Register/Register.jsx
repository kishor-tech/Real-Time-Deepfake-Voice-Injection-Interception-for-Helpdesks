
import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  ShieldCheck,
  User,
  Mail,
  Lock,
  Eye,
  EyeOff,
  ArrowRight,
  CheckCircle,
  AlertCircle
} from "lucide-react";

import api from "../../api/axios";
import "./Register.css";

const Register = () => {
  const navigate = useNavigate();

  const [form, setForm] = useState({
    name: "",
    email: "",
    password: "",
    confirmPassword: ""
  });

  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [loading, setLoading] = useState(false);

  const handleChange = (e) => {
    setForm({
      ...form,
      [e.target.name]: e.target.value
    });
  };

  const handleRegister = async (e) => {
    e.preventDefault();

    setError("");
    setSuccess("");

    if (
      !form.name.trim() ||
      !form.email.trim() ||
      !form.password ||
      !form.confirmPassword
    ) {
      setError("Please fill in all fields.");
      return;
    }

    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email.trim())) {
      setError("Please enter a valid email address.");
      return;
    }

    if (form.password.length < 8) {
      setError("Password must contain at least 8 characters.");
      return;
    }

    if (form.password.length > 72) {
      setError("Password cannot exceed 72 characters.");
      return;
    }

    if (form.password !== form.confirmPassword) {
      setError("Passwords do not match.");
      return;
    }

    setLoading(true);

    try {
      const response = await api.post("/auth/register", {
        name: form.name.trim(),
        email: form.email.trim().toLowerCase(),
        password: form.password
      });

      setSuccess(
        response.data.message ||
        "Account created successfully. Redirecting to login..."
      );

      setForm({
        name: "",
        email: "",
        password: "",
        confirmPassword: ""
      });

      setTimeout(() => {
        navigate("/login");
      }, 1200);

    } catch (err) {
      if (err.response) {
        const status = err.response.status;
        const detail = err.response.data?.detail;

        if (status === 409) {
          setError("An account with this email already exists.");
        } else if (status === 422) {
          setError(
            Array.isArray(detail)
              ? detail.map(item => item.msg).join(", ")
              : detail || "Invalid registration details."
          );
        } else {
          setError(
            typeof detail === "string"
              ? detail
              : "Registration failed. Please try again."
          );
        }
      } else {
        setError(
          "Cannot connect to VoiceGuard AI server. Please try again."
        );
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="vg-register-page">
      <div className="vg-register-glow vg-register-glow-one"></div>
      <div className="vg-register-glow vg-register-glow-two"></div>

      <div className="vg-register-container">
        <div className="vg-register-brand">
          <Link to="/" className="vg-auth-home-btn">
            <span>←</span> Home
          </Link>

          <div className="vg-register-brand-icon">
            <ShieldCheck size={30} />
          </div>

          <h1>VoiceGuard <span>AI</span></h1>
          <p>Intelligent Voice Security Platform</p>
        </div>

        <div className="vg-register-card">
          <div className="vg-register-heading">
            <h2>Create Account</h2>
            <p>
              Join VoiceGuard AI to protect your voice communications.
            </p>
          </div>

          <form onSubmit={handleRegister}>
            <label className="vg-register-label" htmlFor="register-name">
              Full Name
            </label>

            <div className="vg-register-input">
              <User size={19} />

              <input
                id="register-name"
                name="name"
                type="text"
                placeholder="Enter your full name"
                value={form.name}
                onChange={handleChange}
                autoComplete="name"
              />
            </div>

            <label className="vg-register-label" htmlFor="register-email">
              Email Address
            </label>

            <div className="vg-register-input">
              <Mail size={19} />

              <input
                id="register-email"
                name="email"
                type="email"
                placeholder="Enter your email"
                value={form.email}
                onChange={handleChange}
                autoComplete="email"
              />
            </div>

            <label className="vg-register-label" htmlFor="register-password">
              Password
            </label>

            <div className="vg-register-input">
              <Lock size={19} />

              <input
                id="register-password"
                name="password"
                type={showPassword ? "text" : "password"}
                placeholder="Create a password (8+ characters)"
                value={form.password}
                onChange={handleChange}
                autoComplete="new-password"
              />

              <button
                type="button"
                className="vg-register-eye"
                onClick={() => setShowPassword(!showPassword)}
                aria-label="Toggle password visibility"
              >
                {showPassword ? <EyeOff size={19} /> : <Eye size={19} />}
              </button>
            </div>

            <label
              className="vg-register-label"
              htmlFor="register-confirm-password"
            >
              Confirm Password
            </label>

            <div className="vg-register-input">
              <Lock size={19} />

              <input
                id="register-confirm-password"
                name="confirmPassword"
                type={showConfirmPassword ? "text" : "password"}
                placeholder="Re-enter your password"
                value={form.confirmPassword}
                onChange={handleChange}
                autoComplete="new-password"
              />

              <button
                type="button"
                className="vg-register-eye"
                onClick={() =>
                  setShowConfirmPassword(!showConfirmPassword)
                }
                aria-label="Toggle confirm password visibility"
              >
                {showConfirmPassword ? (
                  <EyeOff size={19} />
                ) : (
                  <Eye size={19} />
                )}
              </button>
            </div>

            <div className="vg-register-note">
              <CheckCircle size={16} />
              New public accounts are registered as Customers.
            </div>

            {error && (
              <div className="vg-register-message error">
                <AlertCircle size={17} />
                {error}
              </div>
            )}

            {success && (
              <div className="vg-register-message success">
                <CheckCircle size={17} />
                {success}
              </div>
            )}

            <button
              type="submit"
              className="vg-register-button"
              disabled={loading}
            >
              {loading ? "Creating Account..." : "Create Account"}
              {!loading && <ArrowRight size={19} />}
            </button>
          </form>

          <div className="vg-register-divider">
            <span>OR</span>
          </div>

          <p className="vg-register-switch">
            Already have an account?
            <Link to="/login"> Sign In</Link>
          </p>
        </div>

        <p className="vg-register-footer">
          © {new Date().getFullYear()} VoiceGuard AI. All rights reserved.
        </p>
      </div>
    </div>
  );
};

export default Register;
