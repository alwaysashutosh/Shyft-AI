import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { ArrowRight, Loader2, LogIn } from "lucide-react";

import { ErrorAlert } from "@/components/common/ErrorAlert";
import { FormField } from "@/components/common/FormField";
import { PageContainer } from "@/components/layout/PageContainer";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { useAppContext } from "@/hooks/useAppContext";
import { authService } from "@/services/authService";

export function LoginPage() {
  const { setAuthSession, isAuthenticated } = useAppContext();
  const navigate = useNavigate();
  const location = useLocation();
  const destination =
    location.state?.from?.pathname
      ? `${location.state.from.pathname}${location.state.from.search || ""}`
      : "/dashboard";

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError(null);
    if (!email.trim() || !password) {
      setError("Please enter your email address and password.");
      return;
    }

    setIsSubmitting(true);
    try {
      const session = await authService.login({
        email: email.trim(),
        password,
      });
      setAuthSession(session);
      navigate(destination, { replace: true });
    } catch (err) {
      setError(err?.message || "Invalid email address or password.");
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <PageContainer
      title="Welcome back"
      description="Sign in to manage your businesses, visual drafts, and published websites."
    >
      <div className="mx-auto max-w-md">
        {isAuthenticated ? (
          <Card className="border-border/90 shadow-2xs">
            <CardContent className="space-y-4 p-6 text-center">
              <p className="text-sm text-foreground font-medium">You are already signed in.</p>
              <Button asChild>
                <Link to="/dashboard">
                  Go to Dashboard
                  <ArrowRight className="h-4 w-4" />
                </Link>
              </Button>
            </CardContent>
          </Card>
        ) : (
          <Card className="border-border/90 shadow-2xs">
            <CardHeader className="border-b bg-secondary/20 pb-4">
              <CardTitle className="flex items-center gap-2 text-lg font-semibold">
                <LogIn className="h-4 w-4 text-primary" />
                Sign in to Shyft Studio
              </CardTitle>
              <CardDescription className="text-xs">
                Use the email address and password you registered with.
              </CardDescription>
            </CardHeader>

            <CardContent className="pt-6">
              <form onSubmit={handleSubmit} className="space-y-4" noValidate>
                {error && <ErrorAlert title="Sign-in failed" message={error} />}

                <FormField id="login-email" label="Email address" required>
                  <Input
                    id="login-email"
                    type="email"
                    autoComplete="email"
                    placeholder="you@yourbusiness.com"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    disabled={isSubmitting}
                  />
                </FormField>

                <FormField id="login-password" label="Password" required>
                  <Input
                    id="login-password"
                    type="password"
                    autoComplete="current-password"
                    placeholder="Enter your password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    disabled={isSubmitting}
                  />
                </FormField>

                <Button type="submit" className="w-full" disabled={isSubmitting}>
                  {isSubmitting ? (
                    <>
                      <Loader2 className="h-4 w-4 animate-spin" />
                      Signing in...
                    </>
                  ) : (
                    <>
                      Sign in
                      <ArrowRight className="h-4 w-4" />
                    </>
                  )}
                </Button>

                <p className="pt-2 text-center text-xs text-muted-foreground">
                  New to Shyft Studio?{" "}
                  <Link
                    to="/register"
                    state={{ from: location.state?.from }}
                    className="font-semibold text-primary hover:underline"
                  >
                    Create your account
                  </Link>
                </p>
              </form>
            </CardContent>
          </Card>
        )}
      </div>
    </PageContainer>
  );
}
