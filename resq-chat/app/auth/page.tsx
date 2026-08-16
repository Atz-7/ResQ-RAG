"use client";

import { FormEvent, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { supabase } from "../../lib/supabase";

export default function AuthPage() {
  const router = useRouter();

  const [mode, setMode] = useState<"signin" | "signup">("signin");

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");

  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    const checkSession = async () => {
      const { data } = await supabase.auth.getSession();

      if (data.session) {
        router.replace("/");
      }
    };

    checkSession();
  }, [router]);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();

    setError("");
    setMessage("");
    setLoading(true);

    try {
      if (!email || !password) {
        setError("Please enter both email and password.");
        return;
      }

      if (password.length < 6) {
        setError("Password must contain at least 6 characters.");
        return;
      }

      if (mode === "signin") {
        const { error } = await supabase.auth.signInWithPassword({
          email,
          password,
        });

        if (error) {
          setError(error.message);
          return;
        }

        router.replace("/");
        router.refresh();

      } else {
        const { data, error } = await supabase.auth.signUp({
          email,
          password,
        });

        if (error) {
          setError(error.message);
          return;
        }

        if (data.session) {
          router.replace("/");
          router.refresh();
        } else {
          setMessage(
            "Account created! Check your email if confirmation is required, then sign in."
          );

          setMode("signin");
        }
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="auth-page">

      <div className="auth-background-circle circle-one" />
      <div className="auth-background-circle circle-two" />

      <section className="auth-card">

        {/* LOGO */}

        <div className="auth-logo">
          <div className="logo-icon">
            🛟
          </div>

          <div>
            <h1>ResQ</h1>
            <span>RAG</span>
          </div>
        </div>

        <p className="auth-tagline">
          Emergency intelligence, when every second matters.
        </p>

        {/* MODE */}

        <div className="auth-tabs">

          <button
            className={mode === "signin" ? "auth-tab active" : "auth-tab"}
            onClick={() => {
              setMode("signin");
              setError("");
              setMessage("");
            }}
          >
            Sign In
          </button>

          <button
            className={mode === "signup" ? "auth-tab active" : "auth-tab"}
            onClick={() => {
              setMode("signup");
              setError("");
              setMessage("");
            }}
          >
            Create Account
          </button>

        </div>

        <form onSubmit={handleSubmit}>

          <label>Email</label>

          <input
            type="email"
            placeholder="you@example.com"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            autoComplete="email"
          />

          <label>Password</label>

          <input
            type="password"
            placeholder="••••••••"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            autoComplete={
              mode === "signin" ? "current-password" : "new-password"
            }
          />

          {error && (
            <div className="auth-error">
              {error}
            </div>
          )}

          {message && (
            <div className="auth-success">
              {message}
            </div>
          )}

          <button
            type="submit"
            className="auth-submit"
            disabled={loading}
          >
            {loading
              ? "Please wait..."
              : mode === "signin"
              ? "Enter ResQ-RAG →"
              : "Create my account →"}
          </button>

        </form>

        <p className="auth-footer">
          {mode === "signin"
            ? "New to ResQ-RAG?"
            : "Already have an account?"}

          <button
            onClick={() =>
              setMode(mode === "signin" ? "signup" : "signin")
            }
          >
            {mode === "signin"
              ? " Create an account"
              : " Sign in"}
          </button>
        </p>

      </section>

    </main>
  );
}