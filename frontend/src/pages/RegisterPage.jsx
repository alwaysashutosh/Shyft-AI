import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { ArrowRight, Loader2, UserPlus } from "lucide-react";

import { ErrorAlert } from "@/components/common/ErrorAlert";
import { FormField } from "@/components/common/FormField";
import { PageContainer } from "@/components/layout/PageContainer";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { useAppContext } from "@/hooks/useAppContext";
import { authService } from "@/services/authService";

export function RegisterPage() {
  const { setAuthSession } = useAppContext();
  const navigate = useNavigate();
  const location = useLocation();
  const destination =
    location.state?.from?.pathname
      ? `${location.state.from.pathname}${location.state.from.search || ""}`
      : "/onboarding";

  const [fullName, setFullName] = useState("");
  const [companyRole, setCompanyRole] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError(null);

    if (fullName.trim().length < 2) {
      setError("Please enter your full name.");
      return;
    }
    if (!email.trim()) {
      setError("Please enter a valid email address.");
      return;
    }
    if (password.length < 8 || !/[a-zA-Z]/.test(password) || !/\d/.test(password)) {
      setError("Password must be at least 8 characters and include a letter and a number.");
      return;
    }

    setIsSubmitting(true);
    try {
      const session = await authService.register({
        fullName: fullName.trim(),
        email: email.trim(),
        password,
        companyRole: companyRole.trim() || null,
      });
      setAuthSession(session);
      navigate(destination, { replace: true });
    } catch (err) {
      setError(err?.message || "Unable to create account. Please try again.");
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <PageContainer
      title="Create your Shyft Studio account"
      description="Start building your personalized business website in just a few guided questions."
    >
      <div className="mx-auto max-w-md">
        <Card className="border-border/90 shadow-2xs">
          <CardHeader className="border-b bg-secondary/20 pb-4">
            <CardTitle className="flex items-center gap-2 text-lg font-semibold">
              <UserPlus className="h-4 w-4 text-primary" />
              Get started
            </CardTitle>
            <CardDescription className="text-xs">
              Includes the Starter Demo Plan for creating and publishing your business websites.
            </CardDescription>
          </CardHeader>

          <CardContent className="pt-6">
            <form onSubmit={handleSubmit} className="space-y-4" noValidate>
              {error && <ErrorAlert title="Registration issue" message={error} />}

              <FormField id="reg-name" label="Your full name" required>
                <Input
                  id="reg-name"
                  autoComplete="name"
                  placeholder="e.g., Meera Sharma"
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  disabled={isSubmitting}
                />
              </FormField>

              <FormField
                id="reg-role"
                label="Your role (optional)"
                hint="e.g., Founder, Clinic Manager, Bakery Owner"
              >
                <Input
                  id="reg-role"
                  placeholder="Business Owner"
                  value={companyRole}
                  onChange={(e) => setCompanyRole(e.target.value)}
                  disabled={isSubmitting}
                />
              </FormField>

              <FormField id="reg-email" label="Email address" required>
                <Input
                  id="reg-email"
                  type="email"
                  autoComplete="email"
                  placeholder="you@yourbusiness.com"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  disabled={isSubmitting}
                />
              </FormField>

              <FormField
                id="reg-password"
                label="Password"
                hint="At least 8 characters with at least one letter and one number."
                required
              >
                <Input
                  id="reg-password"
                  type="password"
                  autoComplete="new-password"
                  placeholder="Create a strong password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  disabled={isSubmitting}
                />
              </FormField>

              <Button type="submit" className="w-full" disabled={isSubmitting}>
                {isSubmitting ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    Creating account...
                  </>
                ) : (
                  <>
                    Create account &amp; continue
                    <ArrowRight className="h-4 w-4" />
                  </>
                )}
              </Button>

              <p className="pt-2 text-center text-xs text-muted-foreground">
                Already have an account?{" "}
                <Link
                  to="/login"
                  state={{ from: location.state?.from }}
                  className="font-semibold text-primary hover:underline"
                >
                  Sign in
                </Link>
              </p>
            </form>
          </CardContent>
        </Card>
      </div>
    </PageContainer>
  );
}
