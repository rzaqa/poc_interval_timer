from __future__ import annotations

from rails_fitness_timer.templates.models import (
    Exercise,
    IntensityTarget,
    TrainingCategory,
    TrainingType,
    WorkoutSection,
    WorkoutTemplate,
)
from rails_fitness_timer.time_settings import (
    CLASSICAL_INTERVAL_TIME_SETTINGS,
    HIIT_LINEAR_TIME_SETTINGS,
    TABATA_BLOCK_TIME_SETTINGS,
)


CLASSICAL_INTERVAL_TRAINING = WorkoutTemplate(
    name="Classical Interval Training",
    category=TrainingCategory.CARDIO,
    training_type=TrainingType.CLASSIC_INTERVAL,
    purpose="Simple work and rest intervals for general conditioning.",
    time_settings=CLASSICAL_INTERVAL_TIME_SETTINGS,
    intensity_target=IntensityTarget.HARD,
    exercises=(
        Exercise("Squats"),
        Exercise("Push-ups"),
        Exercise("Lunges"),
        Exercise("Plank"),
        Exercise("Mountain climbers"),
    ),
)

HIIT_LINEAR = WorkoutTemplate(
    name="HIIT Linear",
    category=TrainingCategory.CARDIO,
    training_type=TrainingType.HIIT,
    purpose="High-intensity cardio, fat loss, conditioning, and power endurance.",
    time_settings=HIIT_LINEAR_TIME_SETTINGS,
    intensity_target=IntensityTarget.HARD,
    exercises=(
        Exercise("Jump squats"),
        Exercise("Push-ups"),
        Exercise("Burpees"),
        Exercise("Mountain climbers"),
        Exercise("High knees"),
    ),
    sections=(
        WorkoutSection(
            name="Line 1",
            rounds=4,
            rest_between_exercises_seconds=10,
            rest_between_rounds_seconds=40,
            rest_after_section_seconds=60,
            exercises=(
                Exercise("Jump squats"),
                Exercise("Push-ups"),
                Exercise("Burpees"),
                Exercise("Mountain climbers"),
            ),
        ),
        WorkoutSection(
            name="Line 2",
            rounds=4,
            rest_between_exercises_seconds=10,
            rest_between_rounds_seconds=40,
            rest_after_section_seconds=60,
            exercises=(
                Exercise("High knees"),
                Exercise("Skater jumps"),
                Exercise("Plank jacks"),
                Exercise("Fast feet"),
            ),
        ),
    ),
)

TABATA_BLOCK = WorkoutTemplate(
    name="Tabata Block",
    category=TrainingCategory.CARDIO,
    training_type=TrainingType.TABATA,
    purpose="Very short and very intense conditioning.",
    time_settings=TABATA_BLOCK_TIME_SETTINGS,
    intensity_target=IntensityTarget.MAX,
    exercises=(
        Exercise("Air squats"),
        Exercise("Push-ups"),
        Exercise("Bike sprint"),
        Exercise("Battle ropes"),
    ),
)

TEMPLATES = (CLASSICAL_INTERVAL_TRAINING, HIIT_LINEAR, TABATA_BLOCK)
