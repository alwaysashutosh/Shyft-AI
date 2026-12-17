import { useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowLeft, ArrowRight, Loader2 } from "lucide-react";

import { ErrorAlert } from "@/components/common/ErrorAlert";
import { PageContainer } from "@/components/layout/PageContainer";
import { OnboardingProgress } from "@/components/onboarding/OnboardingProgress";
import { StepContact } from "@/components/onboarding/StepContact";
import { StepGoal } from "@/components/onboarding/StepGoal";
import { StepIdentity } from "@/components/onboarding/StepIdentity";
import { StepLocation } from "@/components/onboarding/StepLocation";
import { StepReview } from "@/components/onboarding/StepReview";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { useAppContext } from "@/hooks/useAppContext";
import { businessService } from "@/services/businessService";
import {
  INITIAL_ONBOARDING_VALUES,
  ONBOARDING_STEPS,
  buildBusinessPayload,
  validateAllOnboardingSteps,
  validateOnboardingStep,
} from "@/utils/onboardingConfig";

export function OnboardingPage() {
  const navigate = useNavigate();
  const { setActiveBusiness } = useAppContext();

  const [currentStep, setCurrentStep] = useState(0);
  const [maxVisitedStep, setMaxVisitedStep] = useState(0);
  const [values, setValues] = useState(INITIAL_ONBOARDING_VALUES);
  const [errors, setErrors] = useState({});
  const [submitError, setSubmitError] = useState(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  // Synchronous guard against double-click or rapid Enter submissions
  const submitLockRef = useRef(false);

  const stepMeta = ONBOARDING_STEPS[currentStep];
  const isFirstStep = currentStep === 0;
  const isReviewStep = currentStep === ONBOARDING_STEPS.length - 1;

  const handleFieldChange = (field, nextValue) => {
    setValues((prev) => ({ ...prev, [field]: nextValue }));
    if (errors[field]) {
      setErrors((prev) => {
        const updated = { ...prev };
        delete updated[field];
        return updated;
      });
    }
    if (submitError) {
      setSubmitError(null);
    }
  };

  const goToStep = (targetStep) => {
    setErrors({});
    setSubmitError(null);
    setCurrentStep(targetStep);
  };

  const handleNext = () => {
    const stepErrors = validateOnboardingStep(currentStep, values);
    if (Object.keys(stepErrors).length > 0) {
      setErrors(stepErrors);
      return;
    }

    const nextStep = Math.min(currentStep + 1, ONBOARDING_STEPS.length - 1);
    setErrors({});
    setCurrentStep(nextStep);
    setMaxVisitedStep((prev) => Math.max(prev, nextStep));
  };

  const handleBack = () => {
    if (isFirstStep || isSubmitting) return;
    goToStep(currentStep - 1);
  };

  const handleSubmit = async (event) => {
    event.preventDefault();

    if (!isReviewStep) {
      handleNext();
      return;
    }

    if (submitLockRef.current || isSubmitting) return;

    const fullCheck = validateAllOnboardingSteps(values);
    if (!fullCheck.isValid) {
      setCurrentStep(fullCheck.firstInvalidStep);
      setErrors(fullCheck.errors);
      return;
    }

    submitLockRef.current = true;
    setIsSubmitting(true);
    setSubmitError(null);

    try {
      const payload = buildBusinessPayload(values);
      const createdBusiness = await businessService.createBusiness(payload);
      setActiveBusiness(createdBusiness);
      navigate(`/discovery?business_id=${encodeURIComponent(createdBusiness.business_id)}`);
    } catch (err) {
      setSubmitError(
        err?.message ||
          "We couldn't save your business details right now. Please check your connection and try again."
      );
    } finally {
      submitLockRef.current = false;
      setIsSubmitting(false);
    }
  };

  // Allow Enter key on single-line inputs to advance step cleanly without submitting early
  const handleFormKeyDown = (event) => {
    if (event.key === "Enter" && event.target.tagName === "INPUT" && !isReviewStep) {
      event.preventDefault();
      handleNext();
    }
  };

  return (
    <PageContainer
      title="Tell us about your business"
      description="Answer a few quick questions so we can prepare your personalized discovery session."
    >
      <div className="mx-auto max-w-3xl space-y-6">
        <OnboardingProgress
          currentStep={currentStep}
          maxVisitedStep={maxVisitedStep}
          onStepSelect={goToStep}
        />

        {submitError && (
          <ErrorAlert
            title="Could not save business details"
            message={submitError}
          />
        )}

        <Card className="border-border/90 shadow-xs">
          <CardHeader className="border-b bg-secondary/25 pb-5">
            <CardTitle className="font-serif text-xl font-medium">
              {stepMeta.title}
            </CardTitle>
            <CardDescription className="text-sm">
              {stepMeta.subtitle}
            </CardDescription>
          </CardHeader>

          <CardContent className="pt-6">
            <form onSubmit={handleSubmit} onKeyDown={handleFormKeyDown} noValidate>
              {currentStep === 0 && (
                <StepIdentity
                  values={values}
                  errors={errors}
                  onFieldChange={handleFieldChange}
                />
              )}
              {currentStep === 1 && (
                <StepLocation
                  values={values}
                  errors={errors}
                  onFieldChange={handleFieldChange}
                />
              )}
              {currentStep === 2 && (
                <StepGoal
                  values={values}
                  errors={errors}
                  onFieldChange={handleFieldChange}
                />
              )}
              {currentStep === 3 && (
                <StepContact
                  values={values}
                  errors={errors}
                  onFieldChange={handleFieldChange}
                />
              )}
              {currentStep === 4 && (
                <StepReview
                  values={values}
                  onEditStep={goToStep}
                />
              )}

              <div className="mt-8 flex items-center justify-between gap-3 border-t pt-5">
                <Button
                  type="button"
                  variant="outline"
                  onClick={handleBack}
                  disabled={isFirstStep || isSubmitting}
                >
                  <ArrowLeft className="h-4 w-4" />
                  Back
                </Button>

                {!isReviewStep ? (
                  <Button type="button" onClick={handleNext}>
                    Continue
                    <ArrowRight className="h-4 w-4" />
                  </Button>
                ) : (
                  <Button type="submit" disabled={isSubmitting}>
                    {isSubmitting ? (
                      <>
                        <Loader2 className="h-4 w-4 animate-spin" />
                        Saving your business...
                      </>
                    ) : (
                      <>
                        Continue to discovery
                        <ArrowRight className="h-4 w-4" />
                      </>
                    )}
                  </Button>
                )}
              </div>
            </form>
          </CardContent>
        </Card>
      </div>
    </PageContainer>
  );
}
