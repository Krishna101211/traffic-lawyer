import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { Scale, Shield, Smartphone, Zap, HelpCircle } from "lucide-react";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { cn } from "@/lib/utils";

const API_BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";

type Tab = "login" | "signup";

const Login = () => {
  const navigate = useNavigate();
  const [tab, setTab] = useState<Tab>("login");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const [loginForm, setLoginForm] = useState({ username: "", password: "" });
  const [signupForm, setSignupForm] = useState({
    fullName: "",
    username: "",
    password: "",
    confirmPassword: "",
  });

  const handleLogin = async (e: FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/api/auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username: loginForm.username, password: loginForm.password }),
      });
      const data = await res.json();
      if (data.success) {
        localStorage.setItem("lf_user", JSON.stringify(data));
        navigate("/chat");
      } else {
        setError(data.error || "Login failed");
      }
    } catch {
      setError("Backend se connect nahi ho paya. API server chal raha hai?");
    } finally {
      setLoading(false);
    }
  };

  const handleSignup = async (e: FormEvent) => {
    e.preventDefault();
    if (signupForm.password !== signupForm.confirmPassword) {
      setError("Passwords don't match");
      return;
    }
    setError("");
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/api/auth/signup`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username: signupForm.username, password: signupForm.password, full_name: signupForm.fullName }),
      });
      const data = await res.json();
      if (data.success) {
        localStorage.setItem("lf_user", JSON.stringify(data));
        navigate("/chat");
      } else {
        setError(data.error || "Signup failed");
      }
    } catch {
      setError("Backend se connect nahi ho paya. API server chal raha hai?");
    } finally {
      setLoading(false);
    }
  };

  const inputBase =
    "flex h-11 w-full rounded-lg border border-border bg-background px-3 py-2 text-sm text-foreground placeholder:text-muted-foreground focus:border-primary focus:outline-none focus:ring-1 focus:ring-primary/50 transition-colors";

  return (
    <div className="relative flex min-h-screen items-center justify-center overflow-hidden px-4 py-12">
      <div className="pointer-events-none absolute -top-40 -right-40 h-[500px] w-[500px] rounded-full bg-primary/5 blur-[120px]" />
      <div className="pointer-events-none absolute -bottom-40 -left-40 h-[500px] w-[500px] rounded-full bg-primary/5 blur-[120px]" />
      <div className="pointer-events-none absolute top-1/3 left-1/2 h-[300px] w-[300px] -translate-x-1/2 rounded-full bg-primary/3 blur-[100px]" />

      <div className="relative z-10 w-full max-w-md">
        <div className="bg-card/80 backdrop-blur-md border border-border rounded-xl shadow-card overflow-hidden">
          <div className="h-[2px] bg-gradient-to-r from-[#FF9933] via-white to-[#138808]" />

          <div className="px-8 pt-10 pb-8">
            <div className="flex flex-col items-center text-center mb-8">
              <Scale className="h-16 w-16 text-primary mb-4" strokeWidth={1.5} />
              <h1 className="font-serif-display text-3xl font-bold text-primary tracking-wide">
                LAWYER FRIEND
              </h1>
              <p className="font-serif-display italic text-muted-foreground mt-1 text-base">
                Your AI Legal Assistant
              </p>
            </div>

            <div className="flex mb-6 rounded-lg bg-background/60 border border-border/60 p-1">
              {(["login", "signup"] as const).map((t) => (
                <button
                  key={t}
                  type="button"
                  onClick={() => setTab(t)}
                  className={cn(
                    "flex-1 rounded-md py-2 text-sm font-medium uppercase tracking-widest transition-all duration-200",
                    tab === t
                      ? "bg-primary/15 text-primary shadow-sm"
                      : "text-muted-foreground hover:text-foreground",
                  )}
                >
                  {t === "login" ? "Login" : "Sign Up"}
                </button>
              ))}
            </div>

            {tab === "login" ? (
              <form onSubmit={handleLogin} className="space-y-4">
                <div className="space-y-2">
                  <Label htmlFor="login-username" className="text-xs uppercase tracking-wider text-muted-foreground">
                    Username
                  </Label>
                  <Input
                    id="login-username"
                    type="text"
                    placeholder="Enter your username"
                    value={loginForm.username}
                    onChange={(e) => setLoginForm({ ...loginForm, username: e.target.value })}
                    className={inputBase}
                    required
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="login-password" className="text-xs uppercase tracking-wider text-muted-foreground">
                    Password
                  </Label>
                  <Input
                    id="login-password"
                    type="password"
                    placeholder="Enter your password"
                    value={loginForm.password}
                    onChange={(e) => setLoginForm({ ...loginForm, password: e.target.value })}
                    className={inputBase}
                    required
                  />
                </div>
                <button
                  type="submit"
                  className="w-full h-11 rounded-lg font-semibold uppercase tracking-widest text-xs text-primary border border-primary/30 bg-gradient-to-r from-primary/20 to-primary/5 hover:from-primary/30 hover:to-primary/10 transition-all duration-300 hover:shadow-[0_0_20px_-4px_hsl(42_55%_60%/0.3)]"
                >
                  Login
                </button>
              </form>
            ) : (
              <form onSubmit={handleSignup} className="space-y-4">
                <div className="space-y-2">
                  <Label htmlFor="signup-name" className="text-xs uppercase tracking-wider text-muted-foreground">
                    Full Name
                  </Label>
                  <Input
                    id="signup-name"
                    type="text"
                    placeholder="Enter your full name"
                    value={signupForm.fullName}
                    onChange={(e) => setSignupForm({ ...signupForm, fullName: e.target.value })}
                    className={inputBase}
                    required
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="signup-username" className="text-xs uppercase tracking-wider text-muted-foreground">
                    Username
                  </Label>
                  <Input
                    id="signup-username"
                    type="text"
                    placeholder="Choose a username"
                    value={signupForm.username}
                    onChange={(e) => setSignupForm({ ...signupForm, username: e.target.value })}
                    className={inputBase}
                    required
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="signup-password" className="text-xs uppercase tracking-wider text-muted-foreground">
                    Password
                  </Label>
                  <Input
                    id="signup-password"
                    type="password"
                    placeholder="Create a password"
                    value={signupForm.password}
                    onChange={(e) => setSignupForm({ ...signupForm, password: e.target.value })}
                    className={inputBase}
                    required
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="signup-confirm" className="text-xs uppercase tracking-wider text-muted-foreground">
                    Confirm Password
                  </Label>
                  <Input
                    id="signup-confirm"
                    type="password"
                    placeholder="Confirm your password"
                    value={signupForm.confirmPassword}
                    onChange={(e) => setSignupForm({ ...signupForm, confirmPassword: e.target.value })}
                    className={inputBase}
                    required
                  />
                </div>
                <button
                  type="submit"
                  className="w-full h-11 rounded-lg font-semibold uppercase tracking-widest text-xs text-primary border border-primary/30 bg-gradient-to-r from-primary/20 to-primary/5 hover:from-primary/30 hover:to-primary/10 transition-all duration-300 hover:shadow-[0_0_20px_-4px_hsl(42_55%_60%/0.3)]"
                >
                  Create Account
                </button>
              </form>
            )}

            <div className="flex items-center justify-between mt-5 text-xs">
              <button type="button" className="text-muted-foreground hover:text-primary transition-colors">
                Forgot Password?
              </button>
              <button type="button" className="text-muted-foreground hover:text-primary transition-colors">
                Help
              </button>
            </div>

            <div className="flex items-center justify-center gap-3 mt-6">
              {[
                { icon: Shield, label: "SECURE" },
                { icon: Smartphone, label: "MOBILE" },
                { icon: Zap, label: "FAST" },
              ].map(({ icon: Icon, label }) => (
                <span
                  key={label}
                  className="inline-flex items-center gap-1 rounded-full bg-success/10 border border-success/20 px-2.5 py-1 text-[10px] font-semibold uppercase tracking-wider text-success"
                >
                  <Icon className="h-3 w-3" />
                  {label}
                </span>
              ))}
            </div>
          </div>
        </div>

        <p className="mt-6 text-center text-xs italic text-muted-foreground/60 font-serif-display">
          "Justice is the constant and perpetual will to render to every man his due."
          <br />
          <span className="not-italic text-muted-foreground/40 mt-1 inline-block">-- Corpus Juris Civilis</span>
        </p>
      </div>
    </div>
  );
};

export default Login;
