# The interview: learn what a designer needs to know, without guessing.
#
# 1. Read the request and keep only what it literally says (product, place, page type).
# 2. Ask only for what is still missing, with questions that fit the kind of product.
# 3. Push back once on vague answers, with examples that fit the product.
# 4. Remember the answers in handmade.system.json, so nobody is asked twice.
#
# Nothing is invented. A fact nobody gave stays missing and the prompt tells the AI
# to ask for it or leave a marked slot.

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass, field

# ---------- domains ----------
# Each domain: trigger words, specific questions (key, question, example answer) and audience examples.

@dataclass(frozen=True)
class Domain:
    name: str
    words: tuple[str, ...]
    questions: tuple[tuple[str, str, str], ...]
    audience_examples: str


DOMAINS: tuple[Domain, ...] = (
    Domain("food", ("bakery", "cafe", "coffee", "restaurant", "food", "kitchen", "pizza", "butchery", "catering", "juice"),
           (("ordering", "How do customers buy: walk in, order ahead for pickup, delivery or a mix?",
             "walk in and messaging orders for pickup"),
            ("best_sellers", "What are your three best sellers? Add prices if you know them.",
             "sourdough loaf, cinnamon rolls, celebration cakes (add your prices)"),
            ("hours", "When are you open?", "Monday to Saturday, morning to evening")),
           "students buying breakfast, nearby families, offices ordering for meetings"),
    Domain("retail", ("shop", "store", "duka", "boutique", "hardware", "pharmacy", "supermarket", "kiosk", "electronics"),
           (("catalogue", "Roughly how many products and in which main categories?", "phones, accessories and repairs"),
            ("buying", "How do people pay and get their items?", "card or mobile money, local delivery or pickup"),
            ("trust", "What makes people trust you over the shop next door?", "genuine products with a written warranty")),
           "repeat customers on phones, first-time buyers comparing prices"),
    Domain("health", ("clinic", "hospital", "health", "pharmacy", "dental", "medical", "patient", "nurse", "doctor"),
           (("users_tasks", "What is the one task staff do most often on this screen?", "see who is waiting and for how long"),
            ("data", "Which numbers or records matter most?", "visits today, stock below reorder level, staff on duty"),
            ("constraints", "Any rules about privacy or devices?", "shared desktops, no patient names on the overview")),
           "nurses at a reception desk, clinic managers on shared desktops"),
    Domain("education", ("school", "college", "university", "student", "parent", "teacher", "course", "fees", "tuition"),
           (("users_tasks", "What do people come here to do first?", "check the fee balance and pay"),
            ("payments", "How are payments made and confirmed?", "bank transfer or mobile payment, receipt by SMS or email"),
            ("calendar", "Which dates matter most to them?", "term opening dates and exam weeks")),
           "parents on phones with slow data, students on campus Wi-Fi"),
    Domain("finance", ("bank", "sacco", "loan", "savings", "insurance", "fintech", "wallet", "payments", "invest"),
           (("products", "Which products or accounts do people use most?", "savings accounts, personal loans, emergency loans"),
            ("trust", "What proves you are safe and regulated?", "your regulator name and years in operation"),
            ("tasks", "What is the first thing a member wants to do?", "check their balance and loan limit")),
           "account holders on mobile phones checking balances monthly"),
    Domain("government", ("county", "government", "ministry", "council", "public", "permit", "license", "tender", "citizen"),
           (("services", "Which services do people come for most?", "business permits and property rates"),
            ("steps", "What documents or steps does the main service need?", "national ID, tax ID and online payment"),
            ("languages", "Which languages must it support?", "the main local languages")),
           "small business owners, journalists, suppliers checking tenders"),
    Domain("software", ("api", "saas", "developer", "sdk", "platform", "tool", "monitoring", "software", "app", "cloud"),
           (("problem", "What problem does it solve, in one sentence a user would say?", "we catch failed payments before customers do"),
            ("proof", "What real proof can the page show: a demo, real numbers, customers who agreed to be named?",
             "a live status page and named customers who agreed"),
            ("pricing", "How is it priced?", "free starter tier, then monthly team plan (add your figures)")),
           "backend engineers and technical leads comparing tools on laptops"),
    Domain("transport", ("matatu", "transport", "logistics", "delivery", "courier", "taxi", "boda", "fleet", "travel"),
           (("service", "What exactly is offered and where?", "same-day parcel delivery within the city"),
            ("pricing", "How is it priced?", "flat rate or distance-based pricing (add your rates)"),
            ("tracking", "What do customers check most often?", "where their parcel is and when it arrives")),
           "online sellers sending parcels, office workers booking deliveries"),
    Domain("events", ("event", "meetup", "conference", "festival", "concert", "wedding", "workshop", "hackathon"),
           (("when_where", "When and where is it?", "date, venue name and city"),
            ("program", "What happens there? Name sessions or speakers if known.", "keynote talks, a panel and a build session"),
            ("join", "How do people sign up and is it free?", "free registration or ticket link, plus seat limit")),
           "attendees and students checking schedules on phones"),
    Domain("portfolio", ("portfolio", "resume", "cv", "personal site", "freelancer", "designer", "photographer"),
           (("work", "Which 3 projects should people see first and what did you do on each?", "a delivery app built end to end"),
            ("role", "Which job or client are you aiming for?", "full-stack or design roles in your target market"),
            ("contact", "How should people contact you?", "email and LinkedIn")),
           "hiring managers skimming on laptops, recruiters on phones"),
    Domain("news", ("news", "magazine", "blog", "article", "newsletter", "journal", "publication", "story"),
           (("topic", "What is the piece or publication about?", "investigative reporting on local infrastructure"),
            ("format", "Which features does it need: pull quotes, footnotes, charts, photos?", "pull quotes, footnotes and charts"),
            ("reading", "Where and how do people read it?", "on phones during commutes and on laptops")),
           "readers on phones during commutes, researchers on laptops"),
    Domain("hospitality", ("hotel", "guest house", "airbnb", "lodge", "resort", "spa", "salon", "barber", "beauty"),
           (("offer", "What do you offer, with prices if known?", "main services or room types with starting prices"),
            ("booking", "How do people book?", "online booking, messaging or walk in"),
            ("place", "Where are you and what makes the place special?", "neighbourhood, landmarks and opening hours")),
           "local visitors and travellers booking on their phones"),
    Domain("agriculture", ("farm", "farmer", "agri", "crop", "dairy", "maize", "coffee farm", "cooperative", "livestock"),
           (("users_tasks", "What do farmers or buyers come here to do?", "check this week's market prices"),
            ("data", "Which numbers matter most?", "price per kg by market and the change from last week"),
            ("access", "How do they get online?", "basic Android phones on mobile data")),
           "smallholder farmers on basic phones, extension officers"),
    Domain("nonprofit", ("nonprofit", "ngo", "charity", "foundation", "initiative", "cbo", "community", "donation", "volunteer"),
           (("cause", "What is the mission or cause, in one clear sentence?", "clean drinking water for rural schools"),
            ("proof", "What real impact can the page show: numbers, completed projects or stories?",
             "completed projects and verified impact figures"),
            ("action", "What is the primary action visitors should take?", "donate online or sign up as a volunteer")),
           "individual donors on phones, partner organisations and volunteers"),
)

GENERIC_DOMAIN = Domain("general", (), (("goal", "What should a person be able to do on this screen?", "book an appointment"),), "")


# Words that say little about the trade: a "barber shop" is a barber before it is a shop.
WEAK_WORDS = {"shop", "store", "app", "tool", "platform", "public", "software", "kiosk", "community"}


def detect_domain(text: str) -> Domain:
    low = text.lower()
    best, best_hits = GENERIC_DOMAIN, 0.0
    for d in DOMAINS:
        hits = sum(0.5 if w in WEAK_WORDS else 1 for w in d.words if re.search(rf"\b{re.escape(w)}s?\b", low))
        if hits > best_hits:
            best, best_hits = d, hits
    return best


# ---------- reading the request ----------

PLACE = re.compile(r"\b(?:in|at|near|around|based in|from)\s+((?:[A-Z][\w'’-]+)(?:\s+(?:[A-Z][\w'’-]+|Town|City))*)")
PRODUCT = re.compile(
    r"\bfor\s+(?:(?:a|an|my|our|the|this)\s+)?((?:[a-z][\w'’-]*\s+){0,5}?[a-z][\w'’-]*)"
    r"(?=\s+(?:in|at|near|that|which|who|with|where|so|for|to|and|based|located|serving|run|operating)\b|[,.;:!?]|$)", re.I)
# "a dashboard for tracking sales": what follows "for" is a task, not the product.
TASK_WORDS = {"tracking", "managing", "booking", "ordering", "selling", "monitoring", "running", "checking",
              "recording", "sending", "paying", "learning", "finding", "hiring", "renting", "comparing", "viewing",
              "browsing", "buying", "signing", "logging", "collecting", "reporting", "scheduling", "planning"}
TASK_AFTER_FOR = re.compile(r"\bfor\s+(?:" + "|".join(sorted(TASK_WORDS)) + r")\b", re.I)
PAGE_NOUNS = (
    r"landing\s+page|booking\s+page|donation\s+page|pricing\s+page|portfolio\s+site|portfolio\s+page|"
    r"signup\s+form|sign-up\s+form|contact\s+form|web\s+app|online\s+store|e-?commerce\s+site|"
    r"website|site|page|dashboard|portal|app|catalogue|catalog|form|menu|hero|portfolio"
)
PRODUCT_BEFORE_PAGE = re.compile(
    rf"(?:^|\b(?:build|create|make|design|write|need|want)\s+(?:me\s+|us\s+)?)"
    rf"(?:(?:a|an|my|our|the|this)\s+)?"
    rf"([a-z0-9][\w'’-]*(?:\s+[a-z0-9][\w'’-]*){{0,3}})\s+({PAGE_NOUNS})\b",
    re.I,
)
MODIFIER_ONLY_WORDS = {
    "b2b", "b2c", "c2c", "d2c", "mobile", "cloud", "digital", "global", "local", "internal",
    "external", "custom", "enterprise", "client", "customer", "member", "staff", "admin",
}
FILLER_WORDS = {
    "a", "an", "my", "our", "the", "this", "me", "us", "build", "create", "make", "design", "write",
    "need", "want", "new", "simple", "modern", "clean", "nice", "good", "great", "responsive", "minimal",
    "fast", "web", "online", "personal", "landing", "booking", "signup", "sign-up", "donation", "contact",
    "pricing", "portfolio", "menu", "purple", "indigo", "gradient", "dark", "light", "glass", "glassmorphism", "sleek", "bold",
    "cool", "awesome", "beautiful", "pro",
}


def extract(request: str) -> dict[str, str]:
    # Facts the request states literally. Nothing is inferred.
    facts: dict[str, str] = {}
    m = PRODUCT.search(request)
    if m:
        product = m.group(1).strip()
        first = product.split()[0].lower()
        if product.lower() not in ("me", "us", "it", "them", "this", "that") and first not in TASK_WORDS:
            facts["product"] = product
    if "product" not in facts and not TASK_AFTER_FOR.search(request):
        m2 = PRODUCT_BEFORE_PAGE.search(request)
        if m2:
            words = m2.group(1).strip().split()
            while words and words[0].lower() in FILLER_WORDS:
                words.pop(0)
            while words and words[-1].lower() in FILLER_WORDS:
                words.pop()
            if words and any(w.lower() not in FILLER_WORDS for w in words):
                if len(words) == 1 and words[0].lower() in MODIFIER_ONLY_WORDS:
                    facts["product"] = f"{words[0]} {m2.group(2).strip()}"
                else:
                    facts["product"] = " ".join(words)
    m = PLACE.search(request)
    if m:
        facts["place"] = m.group(1).strip()
    return facts


# ---------- vague answers ----------

VAGUE_WORDS = {
    "users", "user", "anyone", "everyone", "everybody", "people", "customers", "clients", "all", "public",
    "general public", "general", "amazing", "awesome", "nice", "good", "great", "cool", "modern", "beautiful",
    "best", "premium", "clean", "simple", "professional", "attractive", "stunning", "perfect", "wow",
    "anything", "whatever", "idk", "not sure", "n/a", "na", "none", "nothing", "very", "and", "a", "the",
    "screen", "page", "landing", "website", "site", "app", "design", "look", "looks", "looking", "it",
}


def is_vague(answer: str) -> bool:
    words = re.findall(r"[a-zA-Z'’]+", answer.lower())
    if not words:
        return True
    specific = [w for w in words if w not in VAGUE_WORDS]
    return len(specific) == 0 or (len(words) <= 2 and len(specific) <= 1 and len(specific[0]) < 4)


# ---------- photos ----------

PHOTO_INTENTS = ("landing", "ecommerce", "portfolio", "app")


def photo_choice(answer: str) -> str:
    # Reads the answer to "own photos or stock?" as own, stock or none. Returns "" when it cannot tell.
    low = answer.lower().strip()
    lacks = re.search(r"\b(?:don'?t|do not|haven'?t|no)\b[^.]*\b(?:have|photos|pictures|images)\b|\bnone\b|\bnot yet\b", low)
    if re.search(r"stock|unsplash|pexels|pixabay|free (?:photos|images|pictures)", low) \
            and not re.search(r"\bno(?:t)? (?:stock|unsplash|pexels)", low):
        return "stock"
    if re.search(r"\b(?:our|my) own\b|\bown (?:photos|pictures|images)\b|\b(?:we|i) (?:have|took|shot)\b|\bours\b", low) \
            and not lacks:
        return "own"
    if re.fullmatch(r"(?:yes|yeah|yep|sure|ok(?:ay)?|fine|go ahead)[.! ]*", low):
        return "stock"
    if lacks or re.fullmatch(r"(?:no|nope)[.! ]*", low):
        return "none"
    return ""


def normalize(key: str, answer: str) -> tuple[str, bool]:
    # Returns the value to store and whether it is still too vague to use.
    if key == "photos":
        choice = photo_choice(answer)
        return (choice or answer), not choice
    return answer, is_vague(answer)


# ---------- the interview ----------

MOOD_CHOICES = ("editorial", "utilitarian", "warm", "playful", "technical", "luxury", "civic")


@dataclass
class Question:
    key: str
    text: str
    example: str
    follow_up: str
    optional: bool = False


@dataclass
class Facts:
    values: dict[str, str] = field(default_factory=dict)
    assumptions: dict[str, str] = field(default_factory=dict)  # kept separate from user answers
    vague: dict[str, str] = field(default_factory=dict)  # key -> what the user said, when still vague
    source: dict[str, str] = field(default_factory=dict)  # key -> request, answer, saved

    def get(self, key: str) -> str:
        return self.values.get(key, "")

    def to_dict(self) -> dict:
        data: dict = {"answers": dict(self.values), "vague": dict(self.vague)}
        if self.assumptions:
            data["assumptions"] = dict(self.assumptions)
        return data

    @classmethod
    def from_dict(cls, data: dict) -> "Facts":
        f = cls()
        for k, v in (data or {}).get("answers", {}).items():
            f.values[k] = v
            f.source[k] = "saved"
        for k, v in (data or {}).get("assumptions", {}).items():
            if k not in f.values:
                f.assumptions[k] = v
        f.vague = dict((data or {}).get("vague", {}))
        return f


# Labelled assumptions for audience and goal only. Never contain digits, currencies or invented business facts.
AUDIENCE_ASSUMPTIONS = {
    "food": "local customers browsing on their phones",
    "retail": "repeat shoppers on mobile phones and first-time buyers comparing items",
    "health": "clinic staff on shared desktops and patients on phones",
    "education": "parents on mobile phones and students on laptops",
    "finance": "account holders checking balances on mobile phones",
    "government": "residents and local business owners on phones and desktops",
    "software": "engineers and technical leads evaluating the product on laptops",
    "transport": "customers booking and tracking trips or deliveries on phones",
    "events": "attendees checking the schedule and registering on phones",
    "portfolio": "hiring managers and prospective clients reviewing work on laptops",
    "news": "readers scanning and reading articles on phones and laptops",
    "hospitality": "local visitors and travellers booking on their phones",
    "agriculture": "farmers and buyers checking updates on mobile phones",
    "nonprofit": "individual supporters on phones and partner organisations on laptops",
    "general": "everyday visitors on phones and laptops",
}

LANDING_GOAL_ASSUMPTIONS = {
    "food": "browse the main offerings and place an order or find the location",
    "retail": "find products by category and start an order or enquiry",
    "hospitality": "review available services and book a slot",
    "health": "find the right service and book an appointment",
    "education": "review programmes and start an application or enquiry",
    "finance": "understand the main accounts and start an application",
    "government": "find the right public service and begin the request",
    "software": "understand what the product does and try it or view documentation",
    "transport": "check coverage and book a trip or delivery",
    "events": "see what is happening and register to attend",
    "portfolio": "review selected work and get in touch",
    "news": "read the latest stories and subscribe",
    "agriculture": "check market information and connect with the service",
    "nonprofit": "understand the mission and donate or volunteer",
    "general": "understand what is offered and take the primary action",
}

INTENT_GOAL_ASSUMPTIONS = {
    "ecommerce": "browse items by category and start a checkout",
    "dashboard": "scan key status at a glance and act on items needing attention",
    "form": "complete and submit the form with clear confirmation",
    "docs": "find the right topic quickly and follow the steps",
    "portfolio": "review selected work and get in touch",
    "app": "complete the primary daily task with minimal friction",
}

ASSUMPTION_SECTIONS = {
    "audience": "hero copy, tone and mobile/desktop emphasis",
    "goal": "primary call to action and main action section",
}


ALLOWED_ASSUMPTION_KEYS = ("audience", "goal")
BENIGN_NUMBER_TERMS = re.compile(r"\b(?:b2b|b2c|c2c|d2c|2d|3d|web3|24/7)\b", re.I)
ASSUMPTION_FORBIDDEN = re.compile(
    r"\d|[$€£¥]|"
    r"\b(?:ksh|kes|usd|eur|gbp|ugx|tzs|ngn|zar|dollars?|euros?|pounds?|shillings?|rupees?|yen|"
    r"hundred|thousand|million|billion)\b",
    re.I,
)
ASSUMPTION_UNVERIFIED_CLAIMS = re.compile(
    r"\b(?:licensed|certified|accredited|award[- ]winning|top[- ]rated|guaranteed|regulated)\b",
    re.I,
)


def validate_assumptions(raw: dict) -> dict[str, str]:
    # Guard AI-proposed assumptions: only audience/goal, no invented figures/currencies or unverified credentials.
    clean: dict[str, str] = {}
    for key, val in (raw or {}).items():
        k = str(key).strip().lower()
        v = str(val or "").strip()
        if not v:
            continue
        if k not in ALLOWED_ASSUMPTION_KEYS:
            raise ValueError(
                f"assumptions may only set 'audience' and 'goal' (got {key!r}); "
                "leave prices, hours, names and statistics as marked slots."
            )
        stripped = BENIGN_NUMBER_TERMS.sub("", v)
        if ASSUMPTION_FORBIDDEN.search(stripped):
            raise ValueError(
                f"assumption for {k!r} must not contain quantities, prices or currencies (got {v!r}); "
                "never invent figures in assumptions."
            )
        if ASSUMPTION_UNVERIFIED_CLAIMS.search(v):
            raise ValueError(
                f"assumption for {k!r} must not include unverified credentials or claims (got {v!r}); "
                "only state credentials the user confirmed."
            )
        clean[k] = v
    return clean


def default_assumptions(request: str, facts: Facts, intent: str) -> dict[str, str]:
    # Offline fallback for missing audience and goal. Grounds in the user's product when no domain matches.
    domain = detect_domain(" ".join([request, facts.get("product")]))
    product = facts.get("product")
    place = facts.get("place")
    safe_product = bool(product) and not ASSUMPTION_FORBIDDEN.search(BENIGN_NUMBER_TERMS.sub("", product))
    safe_place = bool(place) and not ASSUMPTION_FORBIDDEN.search(BENIGN_NUMBER_TERMS.sub("", place))
    out: dict[str, str] = {}
    if not facts.get("audience"):
        if domain.name == "general" and safe_product:
            aud = f"people using {product} on phones and laptops"
        else:
            aud = AUDIENCE_ASSUMPTIONS.get(domain.name, AUDIENCE_ASSUMPTIONS["general"])
        if safe_place:
            aud = f"{aud} in {place}"
        out["audience"] = aud
    if not facts.get("goal"):
        if intent == "landing":
            if domain.name == "general" and safe_product:
                out["goal"] = f"understand what {product} offers and take the primary action"
            else:
                out["goal"] = LANDING_GOAL_ASSUMPTIONS.get(domain.name, LANDING_GOAL_ASSUMPTIONS["general"])
        else:
            out["goal"] = INTENT_GOAL_ASSUMPTIONS.get(intent, LANDING_GOAL_ASSUMPTIONS["general"])
    return out


def apply_answers(facts: Facts, new_answers: dict[str, str]) -> list[tuple[str, str, str]]:
    # Record real user answers and return (key, old_assumption, new_value) for every assumption they replace.
    replaced: list[tuple[str, str, str]] = []
    for key, value in new_answers.items():
        if key in facts.assumptions:
            old = facts.assumptions.pop(key)
            if old != value:
                replaced.append((key, old, value))
        facts.values[key] = value
        facts.source[key] = "answer"
        facts.vague.pop(key, None)
    return replaced


# What a visitor does next on a landing page, by trade. Examples only, never stored as answers.
LANDING_GOALS = {
    "food": "order a cake on WhatsApp", "retail": "find a product and order it", "hospitality": "book a haircut for Saturday",
    "health": "book an appointment", "education": "apply for the next intake", "finance": "open an account",
    "government": "apply for a permit", "software": "start a free trial", "transport": "book a delivery",
    "events": "register for a seat", "portfolio": "invite you to an interview", "news": "subscribe to the newsletter",
    "agriculture": "check this week's prices",
}


def plan(request: str, facts: Facts, intent: str, suggested_mood: str, mood_reason: str = "") -> list[Question]:
    # The questions still worth asking, in the order a designer would ask them.
    domain = detect_domain(" ".join([request, facts.get("product")]))
    place = facts.get("place")
    where = f" in {place}" if place else ""
    qs: list[Question] = []
    if not facts.get("product"):
        qs.append(Question("product", "What is it and what does it do? One line.",
                           "a family bakery that sells bread and celebration cakes",
                           "Name the business or product and what it offers."))
    if not facts.get("audience"):
        example = domain.audience_examples or "who uses it most and on what device"
        qs.append(Question("audience", f"Who uses it most{where} and on what device?", example,
                           f"Be specific about who uses it most. For example: {example}."))
    goal_q = {
        "landing": ("goal", "What should a visitor do after reading this page?", "order a cake on WhatsApp"),
        "ecommerce": ("goal", "What should a shopper be able to do here?", "find a product, see the price, pay with M-Pesa"),
        "dashboard": ("goal", "What decision should this dashboard help someone make each day?", "what to reorder before stock runs out"),
        "form": ("goal", "What happens after someone submits it?", "they get a member number by SMS"),
        "docs": ("goal", "What should a reader be able to do after reading?", "read the weekly price report correctly"),
        "portfolio": ("goal", "What should a visitor do after looking?", "invite you to an interview"),
        "app": ("goal", "What is the main task on this screen?", "pay this term's fees"),
    }[intent]
    if intent == "landing":
        goal_q = (goal_q[0], goal_q[1], LANDING_GOALS.get(domain.name, "contact you on WhatsApp"))
    if not facts.get("goal"):
        qs.append(Question(goal_q[0], goal_q[1], goal_q[2], f"Name one concrete action. For example: {goal_q[2]}."))
    for key, text, example in domain.questions:
        if not facts.get(key):
            qs.append(Question(key, text, example, f"A specific answer helps most. For example: {example}.", optional=True))
    if intent in PHOTO_INTENTS and not facts.get("photos"):
        qs.append(Question("photos", "Do you have your own photos? If not, may we use free stock photos for now?",
                           "we have photos of the shop, or: stock photos are fine for now",
                           "Say 'our own', 'stock is fine' or 'none yet'.", optional=True))
    if not facts.get("mood"):
        qs.append(Question("mood", f"Which mood fits? {', '.join(MOOD_CHOICES)}. Press Enter for {suggested_mood}"
                            + (f" ({mood_reason})." if mood_reason else "."),
                           suggested_mood, "", optional=True))
    if not facts.get("reference"):
        qs.append(Question("reference", "Is there a website, magazine, place or object whose feel you like?",
                           "a shop sign, a magazine or a place you like the look of", "", optional=True))
    return qs


Asker = Callable[[str], str]


def interview(request: str, facts: Facts, intent: str, suggested_mood: str, ask: Asker,
              say: Callable[[str], None], mood_reason: str = "") -> Facts:
    # Ask the planned questions. One follow-up for vague answers. Empty answers stay missing.
    for q in plan(request, facts, intent, suggested_mood, mood_reason):
        answer = ask(f"{q.text}\n  e.g. {q.example}\n> ").strip()
        if q.key == "mood":
            if not answer:
                facts.values["mood"] = suggested_mood
                facts.source["mood"] = "suggested, accepted"
            elif answer.lower() in MOOD_CHOICES:
                facts.values["mood"] = answer.lower()
                facts.source["mood"] = "answer"
            else:
                say(f"  '{answer}' is not one of the moods. Using {suggested_mood}; change it with --mood.")
                facts.values["mood"] = suggested_mood
                facts.source["mood"] = "suggested, accepted"
            continue
        if not answer:
            continue
        answer, vague = normalize(q.key, answer)
        if vague:
            better = ask(f"  {q.follow_up}\n> ").strip() if q.follow_up else ""
            value, still_vague = normalize(q.key, better) if better else ("", True)
            if better and not still_vague:
                answer = value
            else:
                facts.vague[q.key] = better or answer
                continue
        facts.values[q.key] = answer
        facts.source[q.key] = "answer"
    return facts


QUESTION_LABELS = {
    "product": "What it is", "audience": "Who uses it and on what device", "photos": "Where the photos come from", "goal": "What a person should do here",
    "place": "Where it is", "mood": "Mood", "reference": "A reference the user likes",
    "ordering": "How customers buy", "best_sellers": "Best sellers", "hours": "Opening hours",
    "catalogue": "Products and categories", "buying": "How people pay and collect", "trust": "Why people trust them",
    "users_tasks": "The most common task", "data": "The numbers that matter most", "constraints": "Privacy and device rules",
    "payments": "How payments work", "calendar": "Key dates", "products": "Main products", "tasks": "The first task",
    "services": "Main services", "steps": "Documents and steps", "languages": "Languages",
    "problem": "The problem it solves", "proof": "Real proof to show", "pricing": "Pricing",
    "service": "What is offered and where", "tracking": "What customers track", "when_where": "When and where",
    "program": "Program", "join": "How to join", "work": "Projects to show", "role": "Target role",
    "contact": "Contact", "topic": "Topic", "format": "Features needed", "reading": "Where people read it",
    "offer": "What is offered", "booking": "How people book", "access": "How people get online",
    "cause": "Mission or cause", "action": "Primary action",
}


def missing_facts(request: str, facts: Facts, intent: str, suggested_mood: str) -> list[Question]:
    # Facts nobody gave. Audience/goal covered by labelled assumptions are not duplicated here;
    # business facts (prices, hours, names, stats, photos) always stay as marked slots.
    skip = {"mood", "reference"} | set(facts.assumptions)
    return [q for q in plan(request, facts, intent, suggested_mood) if q.key not in skip]


def questions_for_ai(request: str, facts: Facts, intent: str, suggested_mood: str) -> list[dict]:
    # The open questions as data, for an AI tool to ask the user in its own words.
    out = []
    for q in plan(request, facts, intent, suggested_mood):
        out.append({"key": q.key, "question": q.text, "example": q.example, "required": not q.optional})
    return out
