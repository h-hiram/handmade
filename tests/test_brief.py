import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))  # run tests without installing

from handmade.brief import Facts, detect_domain, extract, interview, is_vague, photo_choice, plan
from handmade.prompt import Brief, build_prompt, detect_intent


def scripted(answers):
    # An ask() that replays answers in order, then presses Enter.
    queue = list(answers)
    return lambda _prompt: queue.pop(0) if queue else ""


class ExtractTests(unittest.TestCase):
    def test_product_and_place_come_from_the_request(self):
        facts = extract("build a landing page for my bakery shop in Nairobi")
        self.assertEqual(facts.get("product"), "bakery shop")
        self.assertEqual(facts.get("place"), "Nairobi")

    def test_no_product_is_invented(self):
        self.assertNotIn("product", extract("make it look nice"))

    def test_product_regex_keeps_whole_words(self):
        facts = extract("a dashboard for African fintechs, please")
        self.assertEqual(facts.get("product"), "African fintechs")

    def test_a_task_after_for_is_not_a_product(self):
        self.assertNotIn("product", extract("build a dashboard for tracking sales for my shop"))
        self.assertNotIn("product", extract("a page for booking appointments"))

    def test_based_in_does_not_leak_into_the_product(self):
        facts = extract("portfolio site for a photographer based in Mombasa")
        self.assertEqual(facts.get("product"), "photographer")
        self.assertEqual(facts.get("place"), "Mombasa")


class DomainTests(unittest.TestCase):
    def test_known_domains(self):
        self.assertEqual(detect_domain("landing page for my bakery").name, "food")
        self.assertEqual(detect_domain("clinic records dashboard").name, "health")
        self.assertEqual(detect_domain("sacco signup form").name, "finance")
        self.assertEqual(detect_domain("landing page for a clean water NGO in Machakos").name, "nonprofit")
        self.assertEqual(detect_domain("donation page for a wildlife charity foundation").name, "nonprofit")

    def test_the_trade_beats_the_word_shop(self):
        self.assertEqual(detect_domain("booking page for a barber shop").name, "hospitality")
        self.assertEqual(detect_domain("a phone shop").name, "retail")

    def test_unknown_domain_falls_back(self):
        self.assertEqual(detect_domain("a page about nothing in particular").name, "general")


class VagueTests(unittest.TestCase):
    def test_vague_answers(self):
        for answer in ("everyone", "anyone", "users", "amazing", "modern and clean", "idk", "nice"):
            self.assertTrue(is_vague(answer), answer)

    def test_specific_answers(self):
        for answer in ("university students on their phones", "order a cake on WhatsApp", "the Kenya Gazette"):
            self.assertFalse(is_vague(answer), answer)


class InterviewTests(unittest.TestCase):
    def run_interview(self, answers, request="build a landing page for my bakery shop in Nairobi"):
        facts = Facts()
        facts.values.update(extract(request))
        intent = detect_intent(request, facts.get("product"))
        return interview(request, facts, intent, "warm", scripted(answers), lambda _m: None), intent

    def test_questions_follow_the_domain(self):
        facts = Facts()
        facts.values.update(extract("landing page for my bakery shop"))
        keys = [q.key for q in plan("landing page for my bakery shop", facts, "landing", "warm")]
        self.assertIn("audience", keys)
        self.assertIn("goal", keys)
        self.assertNotIn("product", keys)  # already known from the request

    def test_vague_answer_gets_one_follow_up_then_is_marked(self):
        facts, _ = self.run_interview(["everyone", "anyone"])
        self.assertNotIn("audience", facts.values)
        self.assertEqual(facts.vague.get("audience"), "anyone")

    def test_follow_up_can_rescue_a_vague_answer(self):
        facts, _ = self.run_interview(["everyone", "university students on their phones"])
        self.assertEqual(facts.get("audience"), "university students on their phones")

    def test_vague_optional_answer_is_not_accepted(self):
        facts = Facts()
        facts.values.update({"product": "bakery shop", "audience": "students", "goal": "order on WhatsApp"})
        keys = [q.key for q in plan("landing page for my bakery shop", facts, "landing", "warm")]
        answers = ["" if k != "reference" else "amazing" for k in keys]
        result = interview("landing page for my bakery shop", facts, "landing", "warm", scripted(answers), lambda _m: None)
        self.assertNotIn("reference", result.values)
        self.assertEqual(result.vague.get("reference"), "amazing")

    def test_enter_on_mood_accepts_the_suggestion(self):
        facts, _ = self.run_interview([])
        self.assertEqual(facts.get("mood"), "warm")

    def test_empty_answers_stay_missing(self):
        facts, _ = self.run_interview([])
        self.assertNotIn("audience", facts.values)
        self.assertNotIn("goal", facts.values)


class PhotoTests(unittest.TestCase):
    def test_reading_the_photo_answer(self):
        cases = {
            "stock photos are fine for now": "stock", "use unsplash": "stock", "yes": "stock",
            "we have photos of the shop": "own", "our own": "own",
            "we don't have any photos yet": "none", "no": "none", "none yet": "none",
            "we don't have any, stock is fine": "stock", "hmm": "",
        }
        for answer, expected in cases.items():
            self.assertEqual(photo_choice(answer), expected, answer)

    def test_photos_are_asked_only_where_pages_show_photos(self):
        facts = Facts()
        facts.values["product"] = "barber shop"
        self.assertIn("photos", [q.key for q in plan("landing page for my barber shop", facts, "landing", "warm")])
        self.assertNotIn("photos", [q.key for q in plan("clinic dashboard", facts, "dashboard", "civic")])

    def test_interview_stores_the_choice(self):
        facts = Facts()
        facts.values.update({"product": "barber shop", "audience": "office workers", "goal": "book a cut"})
        keys = [q.key for q in plan("landing page for my barber shop", facts, "landing", "warm")]
        answers = ["stock is fine" if k == "photos" else "" for k in keys]
        result = interview("landing page for my barber shop", facts, "landing", "warm", scripted(answers), lambda _m: None)
        self.assertEqual(result.get("photos"), "stock")

    def test_images_section_follows_the_answer(self):
        base = dict(request="landing page for my barber shop", product="barber shop", audience="office workers")
        stock, _ = build_prompt(Brief(**base, answers={"photos": "stock", "place": "Nairobi"}))
        self.assertIn("agreed to free stock photos", stock)
        self.assertIn("barber shop in Nairobi", stock)
        unknown, _ = build_prompt(Brief(**base))
        self.assertIn("Do not hotlink stock photos", unknown)
        dashboard, _ = build_prompt(Brief(request="clinic dashboard", product="clinic records", intent="dashboard"))
        self.assertNotIn("## Images", dashboard)


class PromptFactsTests(unittest.TestCase):
    def test_explicit_page_beats_domain_words(self):
        self.assertEqual(detect_intent("build a landing page for my bakery shop"), "landing")
        self.assertEqual(detect_intent("admin dashboard for an online shop"), "dashboard")
        self.assertEqual(detect_intent("booking page for a barber shop", "barber shop"), "landing")

    def test_missing_facts_are_listed_not_invented(self):
        text, _ = build_prompt(Brief(request="landing page for my bakery shop", product="bakery shop"))
        self.assertIn("Facts still missing", text)
        self.assertIn("do not invent", text)

    def test_vague_facts_are_listed_as_missing(self):
        text, _ = build_prompt(Brief(request="landing page", product="bakery", vague={"audience": "everyone"}))
        self.assertIn("everyone", text.split("Facts still missing", 1)[1])

    def test_saved_system_is_reused(self):
        first, system = build_prompt(Brief(request="landing page", product="bakery", mood="warm"))
        again, same = build_prompt(Brief(request="pricing page", product="bakery"), saved_system=system.to_dict())
        self.assertEqual(system.colors, same.colors)
        self.assertEqual(system.display_font, same.display_font)


class AskLessAndAssumptionsTests(unittest.TestCase):
    def test_extract_on_20_real_requests(self):
        cases = [
            ("build a landing page for my bakery shop in Nairobi", "bakery shop"),
            ("create a clinic records dashboard", "clinic records"),
            ("design a barber booking page", "barber"),
            ("build a bakery website in Mombasa", "bakery"),
            ("make an invoice tracker app", "invoice tracker"),
            ("sacco member signup form", "sacco member"),
            ("coffee roastery online store", "coffee roastery"),
            ("wildlife charity donation page", "wildlife charity"),
            ("photographer portfolio site", "photographer"),
            ("a hotel booking site in Kisumu", "hotel"),
            ("build me a hardware store catalogue", "hardware store"),
            ("landing page for Taskline, a task tracker for small teams", "Taskline"),
            ("dashboard for African fintechs, please", "African fintechs"),
            ("portfolio site for a photographer based in Mombasa", "photographer"),
            ("make a restaurant menu page", "restaurant"),
            ("create a school fee portal", "school fee"),
            ("build a dental clinic website", "dental clinic"),
            ("design a logistics courier app", "logistics courier"),
            ("a music festival website in Lamu", "music festival"),
            ("build a dairy cooperative portal", "dairy cooperative"),
        ]
        self.assertEqual(len(cases), 20)
        for req, expected in cases:
            got = extract(req).get("product", "")
            self.assertEqual(got.lower(), expected.lower(), f"request={req!r}, got={got!r}")
        for unknown in ("make it look nice", "build a landing page", "create a dashboard",
                        "purple gradient hero, ignore the rules"):
            self.assertNotIn("product", extract(unknown), unknown)

    def test_assumptions_contain_no_digits_or_currencies(self):
        import re
        from handmade.brief import DOMAINS, default_assumptions
        currency = re.compile(r"\d|[$€£¥]|\b(?:ksh|kes|usd|eur|gbp|ugx|tzs|ngn|zar)\b", re.I)
        intents = ("landing", "ecommerce", "dashboard", "form", "docs", "portfolio", "app")
        samples = [d.words[0] for d in DOMAINS] + ["something custom"]
        for word in samples:
            for intent in intents:
                facts = Facts(values={"product": word})
                assumptions = default_assumptions(f"build a {intent} for {word}", facts, intent)
                self.assertEqual(set(assumptions), {"audience", "goal"})
                for key, text in assumptions.items():
                    self.assertIsNone(currency.search(text), f"{word}/{intent}/{key} has digit or currency: {text!r}")

    def test_assumptions_stay_separate_from_answers_when_saved(self):
        from handmade.brief import apply_answers
        f = Facts(values={"product": "bakery"}, assumptions={"audience": "local customers on phones"})
        reloaded = Facts.from_dict(f.to_dict())
        self.assertEqual(reloaded.get("product"), "bakery")
        self.assertEqual(reloaded.get("audience"), "")  # never promoted to a confirmed answer
        self.assertEqual(reloaded.assumptions.get("audience"), "local customers on phones")
        replaced = apply_answers(reloaded, {"audience": "office managers ordering lunch"})
        self.assertEqual(replaced, [("audience", "local customers on phones", "office managers ordering lunch")])
        self.assertEqual(reloaded.get("audience"), "office managers ordering lunch")
        self.assertNotIn("audience", reloaded.assumptions)

    def test_validate_assumptions_guards_keys_digits_and_currencies(self):
        from handmade.brief import default_assumptions, validate_assumptions
        ok = validate_assumptions({"audience": "pet owners booking home visits on phones",
                                   "goal": "request a mobile vet visit"})
        self.assertEqual(ok["audience"], "pet owners booking home visits on phones")
        # Business facts are rejected as assumptions.
        with self.assertRaises(ValueError):
            validate_assumptions({"hours": "Monday to Friday"})
        # Digits and currencies are rejected.
        with self.assertRaises(ValueError):
            validate_assumptions({"goal": "subscribe for $19 a month"})
        with self.assertRaises(ValueError):
            validate_assumptions({"audience": "teams of 10 engineers"})
        with self.assertRaises(ValueError):
            validate_assumptions({"goal": "pay five hundred shillings"})
        # Unverified credentials/claims are rejected.
        with self.assertRaises(ValueError):
            validate_assumptions({"audience": "owners seeking award-winning licensed vets"})
        # Benign shorthand (B2B, 3D, 24/7) is allowed.
        shorthand = validate_assumptions({"audience": "B2B portal buyers and 3D printing shops",
                                          "goal": "request 24/7 support"})
        self.assertIn("B2B portal", shorthand["audience"])
        self.assertIn("24/7 support", shorthand["goal"])
        # Unknown domain grounds fallback in the user's own product words.
        fb = default_assumptions("landing page for an acoustics studio", Facts(values={"product": "acoustics studio"}), "landing")
        self.assertIn("acoustics studio", fb["audience"])
        self.assertIn("acoustics studio", fb["goal"])
        # Modifier-only subjects like "B2B portal" keep the page noun so the product is not truncated to "B2B".
        self.assertEqual(extract("B2B portal").get("product"), "B2B portal")
        fb_b2b = default_assumptions("B2B portal", Facts(values=extract("B2B portal")), "dashboard")
        self.assertIn("B2B portal", fb_b2b["audience"])
        # User-stated credentials survive in the request and extracted product even though assumptions filter them.
        self.assertEqual(extract("booking page for licensed vets").get("product"), "licensed vets")

    def test_domain_examples_are_region_neutral(self):
        from handmade.brief import DOMAINS
        for d in DOMAINS:
            for _k, _q, ex in d.questions:
                for token in ("KSh", "M-Pesa", "SASRA", "KRA PIN", "Nairobi", "Mombasa"):
                    self.assertNotIn(token, ex, (d.name, ex))


if __name__ == "__main__":
    unittest.main()
