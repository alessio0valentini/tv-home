"""python3 -m unittest scraper.test_match"""
import unittest

from scraper.match import rate, required_languages

GOOD = ("Lead business process improvement and change management initiatives; efficiency gains; UN reform, "
        "common back office and shared services; strategic planning; performance management; data-driven "
        "business cases; stakeholder engagement. Fluency in English is required. Knowledge of French is desirable.")


class Stars(unittest.TestCase):
    def fit(self, title, text=GOOD):
        return rate(title, text)["fit"]

    def test_core_roles_get_three_stars(self):
        for t in ("Business Transformation Officer P4", "Change Management Specialist", "Management Analyst, P3",
                  "Organizational Development Specialist"):
            self.assertEqual(self.fit(t), 3, t)

    def test_strategy_and_innovation_get_two(self):
        for t in ("Strategy Officer", "Innovation Officer (Business Innovation)"):
            self.assertEqual(self.fit(t), 2, t)

    def test_generic_title_needs_the_description(self):
        self.assertEqual(self.fit("Programme Policy Officer P3"), 1)
        self.assertEqual(self.fit("Programme Policy Officer P3", "Supports country offices with food distribution."), 0)

    def test_other_lines_of_work_are_out(self):
        for t in ("Finance Officer (Accounting)", "Procurement Officer", "Investigations Officer P3",
                  "Evaluation Officer (P4)", "Advanced Analytics and Digital Product Specialist",
                  "Communication Officer (Forestry Initiatives and Programmes)", "Agribusiness Officer",
                  "Project Management Support Specialist [Counter Terrorism] (Field)"):
            self.assertEqual(self.fit(t), 0, t)

    def test_partnerships_product_and_field_are_out_even_with_a_theme(self):
        for t in ("Partnerships Officer (Innovation)", "Digital Product Manager, Innovation",
                  "Supply Chain Officer (Field Operations)"):
            self.assertEqual(self.fit(t), 0, t)

    def test_field_experience_costs_points(self):
        self.assertLess(rate("Strategy Officer", GOOD + " Five years of field experience.")["score"],
                        rate("Strategy Officer", GOOD)["score"])


class Languages(unittest.TestCase):
    def test_required(self):
        for s in ("For this job opening, English and French are required.", "Fluency in French is essential.",
                  "Demonstrated capacity to write technical reports in English and French.",
                  "Fluency in English is required. Fluency in Spanish is required."):
            self.assertTrue(required_languages(s), s)
        self.assertEqual(rate("Strategy Officer", GOOD.replace("Knowledge of French is desirable",
                                                               "Fluency in French is required"))["fit"], 0)

    def test_not_required(self):
        for s in ("Fluency in English is required. Knowledge of French is desirable.",
                  "For this job opening, either English or French is required.",
                  "English and French are the working languages of the United Nations Secretariat.",
                  "Working knowledge (level C) of English and intermediate knowledge (level B) of another "
                  "FAO official language (Arabic, Chinese, French, Russian or Spanish).",
                  "Fluency in a second UN language, in particular French, Spanish or Arabic, is highly desirable.",
                  "Either French or Spanish is desirable."):
            self.assertEqual(required_languages(s), [], s)


if __name__ == "__main__":
    unittest.main()
