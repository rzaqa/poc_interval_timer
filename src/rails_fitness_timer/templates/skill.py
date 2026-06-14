from __future__ import annotations

from rails_fitness_timer.templates.models import (
    Exercise,
    IntensityTarget,
    TrainingCategory,
    TrainingType,
    WorkoutTemplate,
)
from rails_fitness_timer.time_settings import BOXING_ROUNDS_TIME_SETTINGS


BOXING_ROUNDS = WorkoutTemplate(
    name="Boxing Rounds",
    category=TrainingCategory.SKILL,
    training_type=TrainingType.BOXING,
    purpose="Fight conditioning, skill practice, and cardio endurance.",
    time_settings=BOXING_ROUNDS_TIME_SETTINGS,
    intensity_target=IntensityTarget.HARD,
    exercises=(
        Exercise("Jab and cross"),
        Exercise("Footwork"),
        Exercise("Defense"),
        Exercise("Kicks"),
        Exercise("Combinations"),
        Exercise("Freestyle"),
    ),
)

TEMPLATES = (BOXING_ROUNDS,)
