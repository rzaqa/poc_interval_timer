from __future__ import annotations

from rails_fitness_timer.templates.models import (
    Exercise,
    IntensityTarget,
    TrainingCategory,
    TrainingType,
    WorkoutTemplate,
)
from rails_fitness_timer.time_settings import MOBILITY_RESET_TIME_SETTINGS


MOBILITY_RESET = WorkoutTemplate(
    name="Mobility Reset",
    category=TrainingCategory.RECOVERY,
    training_type=TrainingType.MOBILITY,
    purpose="Joint range of motion, movement quality, flexibility, and recovery.",
    time_settings=MOBILITY_RESET_TIME_SETTINGS,
    intensity_target=IntensityTarget.EASY,
    exercises=(
        Exercise("Hip flexor stretch"),
        Exercise("Hamstring stretch"),
        Exercise("Thoracic rotation"),
        Exercise("Child's pose"),
        Exercise("Couch stretch"),
        Exercise("Deep squat hold"),
    ),
    notes="Use slow breathing during each hold.",
)

TEMPLATES = (MOBILITY_RESET,)
