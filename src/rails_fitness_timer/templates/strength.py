from __future__ import annotations

from rails_fitness_timer.templates.models import (
    Exercise,
    IntensityTarget,
    TrainingCategory,
    TrainingType,
    WorkoutSection,
    WorkoutTemplate,
)
from rails_fitness_timer.time_settings import FULL_BODY_CIRCUIT_TIME_SETTINGS


FULL_BODY_CIRCUIT = WorkoutTemplate(
    name="Full-body Circuit",
    category=TrainingCategory.STRENGTH,
    training_type=TrainingType.CIRCUIT,
    purpose="Full-body conditioning, strength endurance, and group training.",
    time_settings=FULL_BODY_CIRCUIT_TIME_SETTINGS,
    intensity_target=IntensityTarget.HARD,
    equipment=("Dumbbells", "Mat"),
    exercises=(
        Exercise("Squats"),
        Exercise("Push-ups"),
        Exercise("Lunges"),
        Exercise("Plank"),
        Exercise("Dumbbell rows"),
        Exercise("Mountain climbers"),
    ),
    sections=(
        WorkoutSection(
            name="Station 1",
            rounds=3,
            rest_between_exercises_seconds=10,
            rest_between_rounds_seconds=10,
            rest_after_section_seconds=60,
            exercises=(
                Exercise("Squats"),
                Exercise("Push-ups"),
                Exercise("Lunges"),
            ),
        ),
        WorkoutSection(
            name="Station 2",
            rounds=3,
            rest_between_exercises_seconds=10,
            rest_between_rounds_seconds=10,
            rest_after_section_seconds=60,
            exercises=(
                Exercise("Plank"),
                Exercise("Dumbbell rows"),
                Exercise("Mountain climbers"),
            ),
        ),
    ),
)

TEMPLATES = (FULL_BODY_CIRCUIT,)
