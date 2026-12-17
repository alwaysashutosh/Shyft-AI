import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { ArrowRight, MessageSquareText } from "lucide-react";

import { ErrorAlert } from "@/components/common/ErrorAlert";
import { ConversationThread } from "@/components/discovery/ConversationThread";
import { DiscoveryAnswerInput } from "@/components/discovery/DiscoveryAnswerInput";
import { DiscoveryCompletedCard } from "@/components/discovery/DiscoveryCompletedCard";
import { DiscoveryProgressPanel } from "@/components/discovery/DiscoveryProgressPanel";
import { PageContainer } from "@/components/layout/PageContainer";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { useAppContext } from "@/hooks/useAppContext";
import { businessService } from "@/services/businessService";
import { discoveryService } from "@/services/discoveryService";

export function DiscoveryPage() {
  const [searchParams] = useSearchParams();
  const queryBusinessId = searchParams.get("business_id");
  const { currentBusiness, currentBusinessId, setActiveBusiness } = useAppContext();

  const resolvedBusinessId = queryBusinessId || currentBusinessId;

  const [session, setSession] = useState(null);
  const [answer, setAnswer] = useState("");
  const [pendingAnswer, setPendingAnswer] = useState(null);
  const [validationError, setValidationError] = useState(null);
  const [isInitialLoading, setIsInitialLoading] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [loadError, setLoadError] = useState(null);
  const [submitError, setSubmitError] = useState(null);

  const submitLockRef = useRef(false);
  const currentBusinessRef = useRef(currentBusiness);
  currentBusinessRef.current = currentBusiness;

  const initializeDiscovery = useCallback(async () => {
    if (!resolvedBusinessId) return;

    setIsInitialLoading(true);
    setLoadError(null);

    try {
      const existingBiz = currentBusinessRef.current;
      if (!existingBiz || existingBiz.business_id !== resolvedBusinessId) {
        const fetchedBusiness = await businessService.getBusinessById(resolvedBusinessId);
        setActiveBusiness(fetchedBusiness);
      }

      const startedSession = await discoveryService.startDiscovery(resolvedBusinessId);
      setSession(startedSession);
    } catch (err) {
      setLoadError(
        err?.message || "We couldn't start your discovery session right now."
      );
    } finally {
      setIsInitialLoading(false);
    }
  }, [resolvedBusinessId, setActiveBusiness]);

  useEffect(() => {
    initializeDiscovery();
  }, [initializeDiscovery]);

  const handleAnswerChange = (nextValue) => {
    setAnswer(nextValue);
    if (validationError) setValidationError(null);
    if (submitError) setSubmitError(null);
  };

  const handleSubmitAnswer = async () => {
    if (!session?.current_question || submitLockRef.current || isSubmitting) return;

    const trimmed = answer.trim();
    if (!trimmed) {
      setValidationError("Please share an answer before continuing.");
      return;
    }

    submitLockRef.current = true;
    setIsSubmitting(true);
    setValidationError(null);
    setSubmitError(null);
    setPendingAnswer(trimmed);
    setAnswer("");

    try {
      const updatedSession = await discoveryService.submitAnswer({
        conversationId: session.conversation_id,
        questionId: session.current_question.question_id,
        answer: trimmed,
      });
      setSession(updatedSession);
      setPendingAnswer(null);
    } catch (err) {
      // Restore typed answer on failure so the user never loses their input
      setAnswer(trimmed);
      setPendingAnswer(null);
      setSubmitError(
        err?.message || "We couldn't save your answer. Please try sending it again."
      );
    } finally {
      submitLockRef.current = false;
      setIsSubmitting(false);
    }
  };

  const isCompleted = session?.status === "completed";

  return (
    <PageContainer
      title="Business Discovery"
      description="Answer one short question at a time so Shyft Studio understands your business and customers."
      isLoading={isInitialLoading}
      loadingMessage="Preparing your personalized discovery interview..."
      error={loadError}
      onRetry={initializeDiscovery}
    >
      {!resolvedBusinessId ? (
        <Card className="max-w-2xl">
          <CardHeader className="space-y-2">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-secondary text-primary">
              <MessageSquareText className="h-5 w-5" />
            </div>
            <CardTitle className="font-serif text-xl font-medium">
              Start with business onboarding
            </CardTitle>
            <CardDescription>
              Tell us a few basics about your business first so discovery can tailor its
              questions to you.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <Button asChild>
              <Link to="/onboarding">
                Start onboarding
                <ArrowRight className="h-4 w-4" />
              </Link>
            </Button>
          </CardContent>
        </Card>
      ) : (
        session && (
          <div className="mx-auto max-w-3xl space-y-5">
            <DiscoveryProgressPanel
              businessName={session.business_name}
              progress={session.progress}
              status={session.status}
            />

            <ConversationThread
              messages={session.messages}
              pendingAnswer={pendingAnswer}
              isThinking={isSubmitting}
            />

            {submitError && (
              <ErrorAlert
                title="Couldn't send your answer"
                message={submitError}
                onRetry={handleSubmitAnswer}
              />
            )}

            {isCompleted ? (
              <DiscoveryCompletedCard session={session} />
            ) : (
              session.current_question && (
                <DiscoveryAnswerInput
                  question={session.current_question}
                  answer={answer}
                  onAnswerChange={handleAnswerChange}
                  onSubmit={handleSubmitAnswer}
                  isSubmitting={isSubmitting}
                  validationError={validationError}
                />
              )
            )}
          </div>
        )
      )}
    </PageContainer>
  );
}
