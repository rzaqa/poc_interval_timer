import unittest

from rails_fitness_timer.templates import DEFAULT_TEMPLATES, TrainingType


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


if __name__ == "__main__":
    unittest.main()
