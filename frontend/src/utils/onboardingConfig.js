import {
  Briefcase,
  Building2,
  CalendarCheck,
  Globe,
  GraduationCap,
  HeartPulse,
  Inbox,
  LayoutGrid,
  Scissors,
  Store,
  Users,
  UtensilsCrossed,
} from "lucide-react";

export const ONBOARDING_STEPS = [
  {
    id: "identity",
    title: "Business identity",
    subtitle: "Tell us what your business is called and what you do.",
  },
  {
    id: "location",
    title: "Business location",
    subtitle: "Where are your customers located?",
  },
  {
    id: "goal",
    title: "Primary objective",
    subtitle: "What matters most for your website right now?",
  },
  {
    id: "contact",
    title: "Contact information",
    subtitle: "How should customers reach you?",
  },
  {
    id: "review",
    title: "Review details",
    subtitle: "Check everything once before moving to discovery.",
  },
];

export const BUSINESS_CATEGORIES = [
  {
    id: "restaurant_cafe",
    label: "Restaurant / Cafe",
    description: "Cafes, bakeries, restaurants, cloud kitchens",
    icon: UtensilsCrossed,
  },
  {
    id: "salon_beauty",
    label: "Salon / Beauty",
    description: "Hair salons, spas, grooming, skincare studios",
    icon: Scissors,
  },
  {
    id: "healthcare_clinic",
    label: "Healthcare / Clinic",
    description: "Dental, medical clinics, physiotherapy, wellness",
    icon: HeartPulse,
  },
  {
    id: "retail_shop",
    label: "Retail / Shop",
    description: "Boutiques, local stores, specialty retail",
    icon: Store,
  },
  {
    id: "consultancy_agency",
    label: "Consultancy / Agency",
    description: "Design, legal, accounting, B2B services",
    icon: Briefcase,
  },
  {
    id: "education_coaching",
    label: "Education / Coaching",
    description: "Tutors, coaching centers, workshops, academies",
    icon: GraduationCap,
  },
  {
    id: "other",
    label: "Other",
    description: "Home services, fitness, events, or any other trade",
    icon: Building2,
  },
];

export const BUSINESS_OBJECTIVES = [
  {
    id: "get_more_customers",
    label: "Get more customers",
    description: "Help local people discover your business and trust you quickly.",
    icon: Users,
  },
  {
    id: "receive_bookings",
    label: "Receive bookings or appointments",
    description: "Make it effortless for visitors to book a slot or visit.",
    icon: CalendarCheck,
  },
  {
    id: "showcase_offerings",
    label: "Showcase products or services",
    description: "Present what you offer clearly with pricing or highlights.",
    icon: LayoutGrid,
  },
  {
    id: "build_online_presence",
    label: "Build an online presence",
    description: "Have a clean, credible website you can share anywhere.",
    icon: Globe,
  },
  {
    id: "receive_inquiries",
    label: "Receive customer inquiries",
    description: "Encourage people to call, message, or ask for quotes.",
    icon: Inbox,
  },
];

export const INITIAL_ONBOARDING_VALUES = {
  businessName: "",
  category: "",
  description: "",
  country: "India",
  city: "",
  address: "",
  primaryGoal: "",
  phone: "",
  email: "",
  existingWebsite: "",
};

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

function isValidOptionalUrl(value) {
  const trimmed = value.trim();
  if (!trimmed) return true;
  try {
    const parsed = new URL(trimmed);
    return parsed.protocol === "http:" || parsed.protocol === "https:";
  } catch {
    return false;
  }
}

export function getCategoryLabel(categoryId) {
  return BUSINESS_CATEGORIES.find((c) => c.id === categoryId)?.label || categoryId;
}

export function getObjectiveLabel(goalId) {
  return BUSINESS_OBJECTIVES.find((o) => o.id === goalId)?.label || goalId;
}

/**
 * Validate fields belonging to a single onboarding step (0-indexed).
 */
export function validateOnboardingStep(stepIndex, values) {
  const errors = {};

  if (stepIndex === 0) {
    const name = values.businessName.trim();
    const desc = values.description.trim();

    if (!name) {
      errors.businessName = "Please enter your business name.";
    } else if (name.length < 2) {
      errors.businessName = "Business name should be at least 2 characters.";
    } else if (name.length > 120) {
      errors.businessName = "Business name must be under 120 characters.";
    }

    if (!values.category) {
      errors.category = "Please choose the category that fits your business best.";
    }

    if (!desc) {
      errors.description = "Please add a short description of what you do.";
    } else if (desc.length < 15) {
      errors.description = "Please write at least 15 characters so we understand your business.";
    } else if (desc.length > 600) {
      errors.description = "Please keep the description under 600 characters.";
    }
  }

  if (stepIndex === 1) {
    if (!values.country.trim()) {
      errors.country = "Please enter your country.";
    }
    if (!values.city.trim()) {
      errors.city = "Please enter your city or town.";
    } else if (values.city.trim().length < 2) {
      errors.city = "City name should be at least 2 characters.";
    }
    if (values.address.trim().length > 250) {
      errors.address = "Address must be under 250 characters.";
    }
  }

  if (stepIndex === 2) {
    if (!values.primaryGoal) {
      errors.primaryGoal = "Please select your main goal for the website.";
    }
  }

  if (stepIndex === 3) {
    const phoneDigits = values.phone.replace(/\D/g, "");
    const email = values.email.trim();

    if (!values.phone.trim()) {
      errors.phone = "Please enter a business phone number.";
    } else if (phoneDigits.length < 7 || phoneDigits.length > 15) {
      errors.phone = "Please enter a valid phone number (7 to 15 digits).";
    }

    if (!email) {
      errors.email = "Please enter a business email address.";
    } else if (!EMAIL_PATTERN.test(email)) {
      errors.email = "Please enter a valid email address (for example, hello@yourbusiness.com).";
    }

    if (!isValidOptionalUrl(values.existingWebsite)) {
      errors.existingWebsite =
        "Please enter a full URL starting with http:// or https://, or leave this blank.";
    }
  }

  return errors;
}

/**
 * Validate all onboarding steps before final submission.
 */
export function validateAllOnboardingSteps(values) {
  for (let step = 0; step < 4; step += 1) {
    const stepErrors = validateOnboardingStep(step, values);
    if (Object.keys(stepErrors).length > 0) {
      return { isValid: false, firstInvalidStep: step, errors: stepErrors };
    }
  }
  return { isValid: true, firstInvalidStep: null, errors: {} };
}

/**
 * Build payload matching POST /api/v1/businesses Pydantic schema.
 */
export function buildBusinessPayload(values) {
  const address = values.address.trim();
  const website = values.existingWebsite.trim();

  return {
    business_name: values.businessName.trim(),
    category: values.category,
    description: values.description.trim(),
    location: {
      country: values.country.trim(),
      city: values.city.trim(),
      address: address || null,
    },
    primary_goal: values.primaryGoal,
    contact: {
      phone: values.phone.trim(),
      email: values.email.trim(),
      website: website || null,
    },
  };
}
