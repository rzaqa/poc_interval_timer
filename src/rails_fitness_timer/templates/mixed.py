from __future__ import annotations

from rails_fitness_timer.templates.models import (
    Exercise,
    IntensityTarget,
    TrainingCategory,
    TrainingType,
    WorkoutTemplate,
)
from rails_fitness_timer.time_settings import EMOM_12_MINUTE_TIME_SETTINGS


EMOM_12_MINUTE = WorkoutTemplate(
    name="12-minute EMOM",
    category=TrainingCategory.MIXED,
    training_type=TrainingType.EMOM,
    purpose="Strength, conditioning, pacing, and work capacity.",
    time_settings=EMOM_12_MINUTE_TIME_SETTINGS,
    intensity_target=IntensityTarget.HARD,
    exercises=(
        Exercise("Kettlebell swings", reps=12),
        Exercise("Push-ups", reps=10),
        Exercise("Goblet squats", reps=12),
    ),
    notes="Rest for the remaining time in each minute.",
)

TEMPLATES = (EMOM_12_MINUTE,)
