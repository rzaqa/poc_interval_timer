import unittest

from rails_fitness_timer.templates import (
    DEFAULT_TEMPLATES,
    TrainingCategory,
    TrainingType,
    format_duration,
)


class DefaultTemplateTest(unittest.TestCase):
    def test_first_prototype_contains_six_training_templates(self) -> None:
        self.assertEqual(len(DEFAULT_TEMPLATES), 6)

    def test_first_prototype_contains_expected_training_types(self) -> None:
        training_types = {template.training_type for template in DEFAULT_TEMPLATES}

        self.assertEqual(
            training_types,
            {
                TrainingType.HIIT,
                TrainingType.CIRCUIT,
                TrainingType.TABATA,
                TrainingType.EMOM,
                TrainingType.BOXING,
                TrainingType.MOBILITY,
            },
        )

    def test_each_default_template_has_exercises_and_purpose(self) -> None:
        for template in DEFAULT_TEMPLATES:
            with self.subTest(template=template.name):
                self.assertGreater(template.exercise_count, 0)
                self.assertTrue(template.purpose)

    def test_default_templates_have_expected_categories(self) -> None:
        categories = {
            template.name: template.category for template in DEFAULT_TEMPLATES
        }

        self.assertEqual(categories["Classic HIIT"], TrainingCategory.CARDIO)
        self.assertEqual(categories["Full-body Circuit"], TrainingCategory.STRENGTH)
        self.assertEqual(categories["Tabata Block"], TrainingCategory.CARDIO)
        self.assertEqual(categories["12-minute EMOM"], TrainingCategory.MIXED)
        self.assertEqual(categories["Boxing Rounds"], TrainingCategory.SKILL)
        self.assertEqual(categories["Mobility Reset"], TrainingCategory.RECOVERY)

    def test_templates_expose_display_ready_key_parameters(self) -> None:
        classic_hiit = DEFAULT_TEMPLATES[0]

        self.assertIn("40/20", classic_hiit.key_parameters)
        self.assertIn("5 exercises", classic_hiit.key_parameters)
        self.assertIn("4 rounds", classic_hiit.key_parameters)

    def test_format_duration_uses_minutes_when_exact(self) -> None:
        self.assertEqual(format_duration(300), "5 min")
        self.assertEqual(format_duration(95), "1:35")


if __name__ == "__main__":
    unittest.main()
