"""Category-specific configurable discovery plans for Shyft Studio."""

from dataclasses import dataclass, field
from typing import Optional

from app.schemas.business import BusinessCategory, BusinessGoal
from app.schemas.discovery import QuestionType

MAX_DISCOVERY_QUESTIONS = 8
MAX_FOLLOW_UPS_PER_TOPIC = 1


@dataclass(frozen=True)
class DiscoveryTopicSpec:
    """Configuration for a single discovery topic within a category plan."""

    field: str
    label: str
    stage: str
    required: bool
    question_type: QuestionType
    default_question: str
    default_suggested_answers: tuple[str, ...] = field(default_factory=tuple)
    goal_priority_boost: tuple[BusinessGoal, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class CategoryDiscoveryPlan:
    """Ordered discovery plan for a specific business category."""

    category: BusinessCategory
    max_questions: int
    topics: tuple[DiscoveryTopicSpec, ...]

    def get_topic(self, field_name: str) -> Optional[DiscoveryTopicSpec]:
        """Return topic spec by canonical field name."""
        for topic in self.topics:
            if topic.field == field_name:
                return topic
        return None

    @property
    def allowed_fields(self) -> set[str]:
        """Return all valid field keys for this category."""
        return {topic.field for topic in self.topics}


def _build_category_plans() -> dict[BusinessCategory, CategoryDiscoveryPlan]:
    return {
        BusinessCategory.RESTAURANT_CAFE: CategoryDiscoveryPlan(
            category=BusinessCategory.RESTAURANT_CAFE,
            max_questions=MAX_DISCOVERY_QUESTIONS,
            topics=(
                DiscoveryTopicSpec(
                    field="cuisine_and_specialties",
                    label="Cuisine & Specialties",
                    stage="Menu & Offerings",
                    required=True,
                    question_type=QuestionType.TEXT,
                    default_question=(
                        "What kind of cuisine or specialties is {business_name} best known for?"
                    ),
                ),
                DiscoveryTopicSpec(
                    field="signature_items",
                    label="Signature Dishes or Drinks",
                    stage="Menu & Offerings",
                    required=True,
                    question_type=QuestionType.TEXT,
                    default_question=(
                        "Which 3 to 5 dishes, drinks, or items do your regular customers order the most?"
                    ),
                ),
                DiscoveryTopicSpec(
                    field="target_customers",
                    label="Typical Guests",
                    stage="Audience & Value",
                    required=True,
                    question_type=QuestionType.MULTI_CHOICE,
                    default_question="Who visits {business_name} most often?",
                    default_suggested_answers=(
                        "Families & groups",
                        "Working professionals",
                        "Students & young adults",
                        "Tourists & weekend visitors",
                        "Local regulars",
                    ),
                ),
                DiscoveryTopicSpec(
                    field="unique_selling_point",
                    label="What Sets You Apart",
                    stage="Audience & Value",
                    required=True,
                    question_type=QuestionType.TEXT,
                    default_question=(
                        "What makes {business_name} special compared to other places in {city}?"
                    ),
                ),
                DiscoveryTopicSpec(
                    field="dining_and_delivery",
                    label="Dining & Delivery Options",
                    stage="Ordering & Visits",
                    required=True,
                    question_type=QuestionType.MULTI_CHOICE,
                    default_question="How can customers enjoy your food and drinks?",
                    default_suggested_answers=(
                        "Dine-in seating",
                        "Takeaway / pickup",
                        "Direct local delivery",
                        "Swiggy / Zomato delivery",
                        "Catering & party orders",
                    ),
                    goal_priority_boost=(BusinessGoal.GET_MORE_CUSTOMERS,),
                ),
                DiscoveryTopicSpec(
                    field="reservation_process",
                    label="Table Bookings",
                    stage="Ordering & Visits",
                    required=False,
                    question_type=QuestionType.SINGLE_CHOICE,
                    default_question="How do guests usually book a table or place an order?",
                    default_suggested_answers=(
                        "Walk-in only",
                        "Call or WhatsApp to reserve",
                        "Online booking request",
                    ),
                    goal_priority_boost=(BusinessGoal.RECEIVE_BOOKINGS,),
                ),
                DiscoveryTopicSpec(
                    field="opening_hours",
                    label="Opening Hours",
                    stage="Ordering & Visits",
                    required=False,
                    question_type=QuestionType.TEXT,
                    default_question="What are your typical opening days and hours?",
                ),
                DiscoveryTopicSpec(
                    field="brand_personality",
                    label="Look & Feel",
                    stage="Brand Style",
                    required=False,
                    question_type=QuestionType.SINGLE_CHOICE,
                    default_question="How should your website feel when a new guest opens it?",
                    default_suggested_answers=(
                        "Warm & cozy",
                        "Modern & minimal",
                        "Vibrant & lively",
                        "Traditional & heritage",
                    ),
                ),
            ),
        ),
        BusinessCategory.SALON_BEAUTY: CategoryDiscoveryPlan(
            category=BusinessCategory.SALON_BEAUTY,
            max_questions=MAX_DISCOVERY_QUESTIONS,
            topics=(
                DiscoveryTopicSpec(
                    field="services_offered",
                    label="Core Services",
                    stage="Services & Pricing",
                    required=True,
                    question_type=QuestionType.TEXT,
                    default_question=(
                        "What are the main salon or beauty services {business_name} is known for?"
                    ),
                ),
                DiscoveryTopicSpec(
                    field="target_audience",
                    label="Clientele",
                    stage="Audience & Value",
                    required=True,
                    question_type=QuestionType.MULTI_CHOICE,
                    default_question="Who are your primary clients?",
                    default_suggested_answers=(
                        "Women",
                        "Men",
                        "Unisex / Families",
                        "Bridal & special occasions",
                    ),
                ),
                DiscoveryTopicSpec(
                    field="appointment_process",
                    label="Appointment Booking",
                    stage="Bookings & Visits",
                    required=True,
                    question_type=QuestionType.SINGLE_CHOICE,
                    default_question="How do clients usually book an appointment with you?",
                    default_suggested_answers=(
                        "Call or WhatsApp",
                        "Online booking form",
                        "Walk-ins welcome",
                        "Both appointments and walk-ins",
                    ),
                    goal_priority_boost=(BusinessGoal.RECEIVE_BOOKINGS,),
                ),
                DiscoveryTopicSpec(
                    field="salon_experience",
                    label="Salon Experience & Differentiator",
                    stage="Audience & Value",
                    required=True,
                    question_type=QuestionType.TEXT,
                    default_question=(
                        "What makes clients choose {business_name} and come back again?"
                    ),
                ),
                DiscoveryTopicSpec(
                    field="pricing_information",
                    label="Pricing Approach",
                    stage="Services & Pricing",
                    required=False,
                    question_type=QuestionType.SINGLE_CHOICE,
                    default_question="Would you like to show service prices on the website?",
                    default_suggested_answers=(
                        "Show starting prices",
                        "Show full menu with prices",
                        "Ask clients to contact for pricing",
                    ),
                ),
                DiscoveryTopicSpec(
                    field="opening_hours",
                    label="Opening Hours",
                    stage="Bookings & Visits",
                    required=False,
                    question_type=QuestionType.TEXT,
                    default_question="What days and hours is your salon open?",
                ),
                DiscoveryTopicSpec(
                    field="brand_personality",
                    label="Brand Vibe",
                    stage="Brand Style",
                    required=False,
                    question_type=QuestionType.SINGLE_CHOICE,
                    default_question="Which style feels closest to your salon?",
                    default_suggested_answers=(
                        "Calm & spa-like",
                        "Chic & modern",
                        "Warm & welcoming",
                        "Luxury & editorial",
                    ),
                ),
            ),
        ),
        BusinessCategory.HEALTHCARE_CLINIC: CategoryDiscoveryPlan(
            category=BusinessCategory.HEALTHCARE_CLINIC,
            max_questions=MAX_DISCOVERY_QUESTIONS,
            topics=(
                DiscoveryTopicSpec(
                    field="medical_specialties",
                    label="Specialties & Focus",
                    stage="Practice & Services",
                    required=True,
                    question_type=QuestionType.TEXT,
                    default_question=(
                        "What medical, dental, or wellness specialties does {business_name} focus on?"
                    ),
                ),
                DiscoveryTopicSpec(
                    field="services_offered",
                    label="Treatments & Services",
                    stage="Practice & Services",
                    required=True,
                    question_type=QuestionType.TEXT,
                    default_question=(
                        "Which key treatments, checkups, or consultations do patients visit you for most?"
                    ),
                ),
                DiscoveryTopicSpec(
                    field="doctor_information",
                    label="Doctor & Team Credentials",
                    stage="Trust & Team",
                    required=True,
                    question_type=QuestionType.TEXT,
                    default_question=(
                        "Tell us briefly about the lead doctor(s) or practitioners and their experience."
                    ),
                ),
                DiscoveryTopicSpec(
                    field="appointment_process",
                    label="Appointment Process",
                    stage="Patient Visits",
                    required=True,
                    question_type=QuestionType.SINGLE_CHOICE,
                    default_question="How should patients book an appointment?",
                    default_suggested_answers=(
                        "Call or WhatsApp reception",
                        "Request a time slot on the website",
                        "Walk-in during clinic hours",
                    ),
                    goal_priority_boost=(BusinessGoal.RECEIVE_BOOKINGS,),
                ),
                DiscoveryTopicSpec(
                    field="patient_audience",
                    label="Patients Served",
                    stage="Trust & Team",
                    required=True,
                    question_type=QuestionType.MULTI_CHOICE,
                    default_question="Who do you primarily care for?",
                    default_suggested_answers=(
                        "Families & general patients",
                        "Children / Pediatrics",
                        "Senior citizens",
                        "Working adults",
                    ),
                ),
                DiscoveryTopicSpec(
                    field="unique_selling_point",
                    label="Why Patients Trust You",
                    stage="Trust & Team",
                    required=True,
                    question_type=QuestionType.TEXT,
                    default_question=(
                        "What makes patients feel confident choosing {business_name}?"
                    ),
                ),
                DiscoveryTopicSpec(
                    field="operating_hours",
                    label="Clinic Hours",
                    stage="Patient Visits",
                    required=False,
                    question_type=QuestionType.TEXT,
                    default_question="What are your clinic days and consultation timings?",
                ),
                DiscoveryTopicSpec(
                    field="brand_personality",
                    label="Clinic Tone",
                    stage="Brand Style",
                    required=False,
                    question_type=QuestionType.SINGLE_CHOICE,
                    default_question="How should the clinic feel to first-time patients online?",
                    default_suggested_answers=(
                        "Calm & reassuring",
                        "Clinical & trustworthy",
                        "Warm & family-friendly",
                    ),
                ),
            ),
        ),
        BusinessCategory.RETAIL_SHOP: CategoryDiscoveryPlan(
            category=BusinessCategory.RETAIL_SHOP,
            max_questions=MAX_DISCOVERY_QUESTIONS,
            topics=(
                DiscoveryTopicSpec(
                    field="product_categories",
                    label="Product Categories",
                    stage="Catalog & Products",
                    required=True,
                    question_type=QuestionType.TEXT,
                    default_question=(
                        "What types of products do you carry at {business_name}?"
                    ),
                ),
                DiscoveryTopicSpec(
                    field="main_products",
                    label="Bestselling Products",
                    stage="Catalog & Products",
                    required=True,
                    question_type=QuestionType.TEXT,
                    default_question=(
                        "Which signature items or bestsellers would you like highlighted first on your website?"
                    ),
                ),
                DiscoveryTopicSpec(
                    field="target_customers",
                    label="Ideal Shoppers",
                    stage="Audience & Value",
                    required=True,
                    question_type=QuestionType.TEXT,
                    default_question="Who typically shops with you in {city}?",
                ),
                DiscoveryTopicSpec(
                    field="shopping_or_inquiry_process",
                    label="Buying & Inquiry Flow",
                    stage="Shopping Experience",
                    required=True,
                    question_type=QuestionType.SINGLE_CHOICE,
                    default_question="How do customers usually buy or inquire after seeing your products?",
                    default_suggested_answers=(
                        "Visit the physical store",
                        "WhatsApp or phone order",
                        "Submit an inquiry for pricing/availability",
                    ),
                    goal_priority_boost=(
                        BusinessGoal.SHOWCASE_OFFERINGS,
                        BusinessGoal.RECEIVE_INQUIRIES,
                    ),
                ),
                DiscoveryTopicSpec(
                    field="delivery_options",
                    label="Delivery & Pickup",
                    stage="Shopping Experience",
                    required=False,
                    question_type=QuestionType.SINGLE_CHOICE,
                    default_question="Do you offer delivery or only in-store pickup?",
                    default_suggested_answers=(
                        "In-store pickup only",
                        "Local city delivery",
                        "Shipping across India",
                    ),
                ),
                DiscoveryTopicSpec(
                    field="unique_selling_point",
                    label="Why Shop With You",
                    stage="Audience & Value",
                    required=True,
                    question_type=QuestionType.TEXT,
                    default_question="What makes customers pick your shop over bigger stores or chains?",
                ),
            ),
        ),
        BusinessCategory.CONSULTANCY_AGENCY: CategoryDiscoveryPlan(
            category=BusinessCategory.CONSULTANCY_AGENCY,
            max_questions=MAX_DISCOVERY_QUESTIONS,
            topics=(
                DiscoveryTopicSpec(
                    field="areas_of_expertise",
                    label="Areas of Expertise",
                    stage="Expertise & Services",
                    required=True,
                    question_type=QuestionType.TEXT,
                    default_question=(
                        "What are the core areas of expertise {business_name} advises clients on?"
                    ),
                ),
                DiscoveryTopicSpec(
                    field="services_offered",
                    label="Services & Deliverables",
                    stage="Expertise & Services",
                    required=True,
                    question_type=QuestionType.TEXT,
                    default_question="Which specific services or packages do clients hire you for most?",
                ),
                DiscoveryTopicSpec(
                    field="target_clients",
                    label="Ideal Clients & Industries",
                    stage="Clients & Differentiation",
                    required=True,
                    question_type=QuestionType.TEXT,
                    default_question="What types of clients or industries do you work with best?",
                ),
                DiscoveryTopicSpec(
                    field="business_differentiation",
                    label="What Sets You Apart",
                    stage="Clients & Differentiation",
                    required=True,
                    question_type=QuestionType.TEXT,
                    default_question="Why do clients choose {business_name} over other firms?",
                ),
                DiscoveryTopicSpec(
                    field="consultation_process",
                    label="Consultation Flow",
                    stage="Inquiries & Next Steps",
                    required=True,
                    question_type=QuestionType.SINGLE_CHOICE,
                    default_question="What should a potential client do first on your website?",
                    default_suggested_answers=(
                        "Book an introductory call",
                        "Send an inquiry form",
                        "Call or WhatsApp directly",
                    ),
                    goal_priority_boost=(
                        BusinessGoal.RECEIVE_INQUIRIES,
                        BusinessGoal.RECEIVE_BOOKINGS,
                    ),
                ),
                DiscoveryTopicSpec(
                    field="brand_personality",
                    label="Brand Tone",
                    stage="Brand Style",
                    required=False,
                    question_type=QuestionType.SINGLE_CHOICE,
                    default_question="How should your firm come across to visitors?",
                    default_suggested_answers=(
                        "Sharp & executive",
                        "Approachable & collaborative",
                        "Creative & design-led",
                    ),
                ),
            ),
        ),
        BusinessCategory.EDUCATION_COACHING: CategoryDiscoveryPlan(
            category=BusinessCategory.EDUCATION_COACHING,
            max_questions=MAX_DISCOVERY_QUESTIONS,
            topics=(
                DiscoveryTopicSpec(
                    field="courses_and_subjects",
                    label="Courses & Subjects",
                    stage="Programs & Curriculum",
                    required=True,
                    question_type=QuestionType.TEXT,
                    default_question=(
                        "Which courses, subjects, or coaching programs does {business_name} offer?"
                    ),
                ),
                DiscoveryTopicSpec(
                    field="target_students",
                    label="Target Learners",
                    stage="Students & Outcomes",
                    required=True,
                    question_type=QuestionType.TEXT,
                    default_question="Who are your programs designed for (age group, exam, or skill level)?",
                ),
                DiscoveryTopicSpec(
                    field="teaching_format",
                    label="Teaching Format",
                    stage="Programs & Curriculum",
                    required=True,
                    question_type=QuestionType.SINGLE_CHOICE,
                    default_question="How are classes or coaching sessions conducted?",
                    default_suggested_answers=(
                        "In-person classroom",
                        "Live online batches",
                        "1-on-1 mentoring",
                        "Hybrid (online & in-person)",
                    ),
                ),
                DiscoveryTopicSpec(
                    field="course_duration",
                    label="Batch & Duration",
                    stage="Programs & Curriculum",
                    required=False,
                    question_type=QuestionType.TEXT,
                    default_question="How long do typical courses or batches run?",
                ),
                DiscoveryTopicSpec(
                    field="enrollment_process",
                    label="Admissions & Trial Flow",
                    stage="Enrollment",
                    required=True,
                    question_type=QuestionType.SINGLE_CHOICE,
                    default_question="How do students or parents usually get started?",
                    default_suggested_answers=(
                        "Book a free demo class",
                        "Submit an admission inquiry",
                        "Call or visit the center",
                    ),
                    goal_priority_boost=(
                        BusinessGoal.RECEIVE_INQUIRIES,
                        BusinessGoal.RECEIVE_BOOKINGS,
                    ),
                ),
                DiscoveryTopicSpec(
                    field="main_differentiator",
                    label="Why Students Succeed Here",
                    stage="Students & Outcomes",
                    required=True,
                    question_type=QuestionType.TEXT,
                    default_question=(
                        "What results, teaching style, or track record makes families choose {business_name}?"
                    ),
                ),
            ),
        ),
        BusinessCategory.OTHER: CategoryDiscoveryPlan(
            category=BusinessCategory.OTHER,
            max_questions=MAX_DISCOVERY_QUESTIONS,
            topics=(
                DiscoveryTopicSpec(
                    field="business_offering",
                    label="Core Offerings",
                    stage="Products & Services",
                    required=True,
                    question_type=QuestionType.TEXT,
                    default_question=(
                        "What specific products or services do customers come to {business_name} for?"
                    ),
                ),
                DiscoveryTopicSpec(
                    field="target_audience",
                    label="Ideal Customers",
                    stage="Audience & Value",
                    required=True,
                    question_type=QuestionType.TEXT,
                    default_question="Who are your best or most frequent customers?",
                ),
                DiscoveryTopicSpec(
                    field="unique_selling_point",
                    label="What Sets You Apart",
                    stage="Audience & Value",
                    required=True,
                    question_type=QuestionType.TEXT,
                    default_question="Why do customers choose {business_name} over other options?",
                ),
                DiscoveryTopicSpec(
                    field="business_workflow",
                    label="How Customers Work With You",
                    stage="Customer Flow",
                    required=True,
                    question_type=QuestionType.SINGLE_CHOICE,
                    default_question="What happens after a customer contacts you or visits your site?",
                    default_suggested_answers=(
                        "They call or WhatsApp for a quote",
                        "They book an appointment or visit",
                        "They browse offerings and send an inquiry",
                    ),
                ),
                DiscoveryTopicSpec(
                    field="brand_identity",
                    label="Website Look & Tone",
                    stage="Brand Style",
                    required=False,
                    question_type=QuestionType.SINGLE_CHOICE,
                    default_question="How should your website feel to someone visiting for the first time?",
                    default_suggested_answers=(
                        "Warm & approachable",
                        "Clean & professional",
                        "Bold & modern",
                        "Traditional & trustworthy",
                    ),
                ),
            ),
        ),
    }


CATEGORY_DISCOVERY_PLANS: dict[BusinessCategory, CategoryDiscoveryPlan] = _build_category_plans()


def get_discovery_plan(category: BusinessCategory | str) -> CategoryDiscoveryPlan:
    """Return the configured discovery plan for a category (defaults to OTHER)."""
    if isinstance(category, str):
        try:
            category = BusinessCategory(category)
        except ValueError:
            category = BusinessCategory.OTHER
    return CATEGORY_DISCOVERY_PLANS.get(category, CATEGORY_DISCOVERY_PLANS[BusinessCategory.OTHER])


def order_topics_for_goal(
    plan: CategoryDiscoveryPlan,
    primary_goal: BusinessGoal | str,
) -> list[DiscoveryTopicSpec]:
    """Order topics naturally (offerings -> audience -> operations), prioritizing goal-aligned topics."""
    try:
        goal_enum = BusinessGoal(primary_goal)
    except ValueError:
        goal_enum = None

    def sort_key(index_and_topic: tuple[int, DiscoveryTopicSpec]) -> tuple[int, int]:
        idx, topic = index_and_topic
        is_goal_match = bool(goal_enum and goal_enum in topic.goal_priority_boost)
        tier = 0 if (topic.required or is_goal_match) else 1
        return (tier, idx)

    return [topic for _, topic in sorted(enumerate(plan.topics), key=sort_key)]
