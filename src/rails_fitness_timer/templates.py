from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class TrainingType(str, Enum):
    HIIT = "HIIT"
    CIRCUIT = "Circuit Training"
    TABATA = "Tabata"
    EMOM = "EMOM"
    BOXING = "Boxing / Kickboxing Rounds"
    MOBILITY = "Mobility / Stretching"


class IntensityTarget(str, Enum):
    EASY = "easy"
    MODERATE = "moderate"
    HARD = "hard"
    MAX = "max effort"


class TrainingCategory(str, Enum):
    CARDIO = "Cardio"
    STRENGTH = "Strength"
    RECOVERY = "Recovery"
    SKILL = "Skill"
    MIXED = "Mixed"


@dataclass(frozen=True)
class Exercise:
    name: str
    duration_seconds: int | None = None
    reps: int | None = None
    notes: str = ""


@dataclass(frozen=True)
class WorkoutTemplate:
    name: str
    category: TrainingCategory
    training_type: TrainingType
    purpose: str
    warmup_seconds: int = 0
    preparation_seconds: int = 0
    work_seconds: int = 0
    rest_seconds: int = 0
    transition_seconds: int = 0
    rounds: int = 1
    blocks: int = 1
    rest_between_rounds_seconds: int = 0
    rest_between_blocks_seconds: int = 0
    cooldown_seconds: int = 0
    side_change_seconds: int = 0
    warning_before_end_seconds: int = 0
    total_duration_seconds: int | None = None
    interval_seconds: int | None = None
    intensity_target: IntensityTarget = IntensityTarget.MODERATE
    equipment: tuple[str, ...] = ()
    sound_signals: tuple[str, ...] = ("start", "stop", "last 10 seconds")
    exercises: tuple[Exercise, ...] = field(default_factory=tuple)
    notes: str = ""

    @property
    def exercise_count(self) -> int:
        return len(self.exercises)

    @property
    def estimated_duration_seconds(self) -> int:
        if self.total_duration_seconds is not None:
            main_duration = self.total_duration_seconds
        else:
            per_exercise = (
                self.work_seconds + self.rest_seconds + self.transition_seconds
            )
            per_round = self.exercise_count * per_exercise
            round_rests = max(self.rounds - 1, 0) * self.rest_between_rounds_seconds
            main_duration = (per_round * self.rounds) + round_rests

        block_rests = max(self.blocks - 1, 0) * self.rest_between_blocks_seconds
        return (
            self.warmup_seconds
            + self.preparation_seconds
            + main_duration
            + block_rests
            + self.cooldown_seconds
        )

    @property
    def key_parameters(self) -> tuple[str, ...]:
        parameters: list[str] = []

        if self.work_seconds and self.rest_seconds:
            parameters.append(f"{self.work_seconds}/{self.rest_seconds}")
        elif self.work_seconds:
            parameters.append(f"{self.work_seconds} sec work")
        elif self.total_duration_seconds:
            parameters.append(format_duration(self.total_duration_seconds))

        if self.exercise_count:
            label = "exercise" if self.exercise_count == 1 else "exercises"
            parameters.append(f"{self.exercise_count} {label}")

        if self.rounds:
            label = "round" if self.rounds == 1 else "rounds"
            parameters.append(f"{self.rounds} {label}")

        if self.blocks > 1:
            parameters.append(f"{self.blocks} blocks")

        return tuple(parameters)


DEFAULT_TEMPLATES: tuple[WorkoutTemplate, ...] = (
    WorkoutTemplate(
        name="Classic HIIT",
        category=TrainingCategory.CARDIO,
        training_type=TrainingType.HIIT,
        purpose="High-intensity cardio, fat loss, conditioning, and power endurance.",
        warmup_seconds=300,
        work_seconds=40,
        rest_seconds=20,
        rounds=4,
        rest_between_rounds_seconds=90,
        cooldown_seconds=300,
        intensity_target=IntensityTarget.HARD,
        exercises=(
            Exercise("Jump squats"),
            Exercise("Push-ups"),
            Exercise("Burpees"),
            Exercise("Mountain climbers"),
            Exercise("High knees"),
        ),
    ),
    WorkoutTemplate(
        name="Full-body Circuit",
        category=TrainingCategory.STRENGTH,
        training_type=TrainingType.CIRCUIT,
        purpose="Full-body conditioning, strength endurance, and group training.",
        warmup_seconds=300,
        work_seconds=40,
        transition_seconds=20,
        rounds=4,
        rest_between_rounds_seconds=90,
        cooldown_seconds=300,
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
    ),
    WorkoutTemplate(
        name="Tabata Block",
        category=TrainingCategory.CARDIO,
        training_type=TrainingType.TABATA,
        purpose="Very short and very intense conditioning.",
        warmup_seconds=300,
        work_seconds=20,
        rest_seconds=10,
        rounds=8,
        blocks=1,
        rest_between_blocks_seconds=60,
        cooldown_seconds=180,
        intensity_target=IntensityTarget.MAX,
        exercises=(
            Exercise("Air squats"),
            Exercise("Push-ups"),
            Exercise("Bike sprint"),
            Exercise("Battle ropes"),
        ),
    ),
    WorkoutTemplate(
        name="12-minute EMOM",
        category=TrainingCategory.MIXED,
        training_type=TrainingType.EMOM,
        purpose="Strength, conditioning, pacing, and work capacity.",
        warmup_seconds=300,
        total_duration_seconds=720,
        interval_seconds=60,
        cooldown_seconds=180,
        intensity_target=IntensityTarget.HARD,
        exercises=(
            Exercise("Kettlebell swings", reps=12),
            Exercise("Push-ups", reps=10),
            Exercise("Goblet squats", reps=12),
        ),
        notes="Rest for the remaining time in each minute.",
    ),
    WorkoutTemplate(
        name="Boxing Rounds",
        category=TrainingCategory.SKILL,
        training_type=TrainingType.BOXING,
        purpose="Fight conditioning, skill practice, and cardio endurance.",
        warmup_seconds=300,
        work_seconds=180,
        rest_seconds=60,
        rounds=6,
        warning_before_end_seconds=10,
        cooldown_seconds=300,
        intensity_target=IntensityTarget.HARD,
        exercises=(
            Exercise("Jab and cross"),
            Exercise("Footwork"),
            Exercise("Defense"),
            Exercise("Kicks"),
            Exercise("Combinations"),
            Exercise("Freestyle"),
        ),
    ),
    WorkoutTemplate(
        name="Mobility Reset",
        category=TrainingCategory.RECOVERY,
        training_type=TrainingType.MOBILITY,
        purpose="Joint range of motion, movement quality, flexibility, and recovery.",
        preparation_seconds=30,
        work_seconds=45,
        transition_seconds=15,
        rounds=1,
        side_change_seconds=45,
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
    ),
)


def get_default_templates() -> tuple[WorkoutTemplate, ...]:
    return DEFAULT_TEMPLATES


def format_duration(seconds: int) -> str:
    minutes, remaining_seconds = divmod(seconds, 60)
    if remaining_seconds == 0:
        return f"{minutes} min"
    return f"{minutes}:{remaining_seconds:02d}"
