from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from rails_fitness_timer.time_settings import WorkoutTimeSettings


class TrainingType(str, Enum):
    CLASSIC_INTERVAL = "Classical Interval Training"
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
class WorkoutSection:
    name: str
    exercises: tuple[Exercise, ...] = field(default_factory=tuple)
    rounds: int = 1
    rest_between_exercises_seconds: int = 0
    rest_between_rounds_seconds: int = 0
    rest_after_section_seconds: int = 0

    @property
    def exercise_count(self) -> int:
        return len(self.exercises)


@dataclass(frozen=True)
class WorkoutTemplate:
    name: str
    category: TrainingCategory
    training_type: TrainingType
    purpose: str
    time_settings: WorkoutTimeSettings = field(default_factory=WorkoutTimeSettings)
    intensity_target: IntensityTarget = IntensityTarget.MODERATE
    equipment: tuple[str, ...] = ()
    sound_signals: tuple[str, ...] = ("start", "stop", "last 10 seconds")
    exercises: tuple[Exercise, ...] = field(default_factory=tuple)
    sections: tuple[WorkoutSection, ...] = field(default_factory=tuple)
    notes: str = ""

    @property
    def warmup_seconds(self) -> int:
        return self.time_settings.warmup_seconds

    @property
    def preparation_seconds(self) -> int:
        return self.time_settings.preparation_seconds

    @property
    def work_seconds(self) -> int:
        return self.time_settings.work_seconds

    @property
    def rest_seconds(self) -> int:
        return self.time_settings.rest_seconds

    @property
    def transition_seconds(self) -> int:
        return self.time_settings.transition_seconds

    @property
    def rounds(self) -> int:
        return self.time_settings.rounds

    @property
    def blocks(self) -> int:
        return self.time_settings.blocks

    @property
    def rest_between_rounds_seconds(self) -> int:
        return self.time_settings.rest_between_rounds_seconds

    @property
    def rest_between_blocks_seconds(self) -> int:
        return self.time_settings.rest_between_blocks_seconds

    @property
    def cooldown_seconds(self) -> int:
        return self.time_settings.cooldown_seconds

    @property
    def side_change_seconds(self) -> int:
        return self.time_settings.side_change_seconds

    @property
    def warning_before_end_seconds(self) -> int:
        return self.time_settings.warning_before_end_seconds

    @property
    def total_duration_seconds(self) -> int | None:
        return self.time_settings.total_duration_seconds

    @property
    def interval_seconds(self) -> int | None:
        return self.time_settings.interval_seconds

    @property
    def exercise_count(self) -> int:
        if self.sections:
            return sum(section.exercise_count for section in self.sections)
        return len(self.exercises)

    @property
    def section_count(self) -> int:
        return len(self.sections)

    @property
    def section_label(self) -> str:
        if self.training_type == TrainingType.CIRCUIT:
            return "Station"
        if self.training_type == TrainingType.HIIT:
            return "Line"
        return "Section"

    @property
    def estimated_duration_seconds(self) -> int:
        if self.total_duration_seconds is not None:
            main_duration = self.total_duration_seconds
        elif self.sections:
            main_duration = sections_duration_seconds(self.sections, self.work_seconds)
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

        if self.section_count:
            label = self.section_label.lower()
            label = label if self.section_count == 1 else f"{label}s"
            parameters.append(f"{self.section_count} {label}")

        if self.rounds:
            label = "round" if self.rounds == 1 else "rounds"
            parameters.append(f"{self.rounds} {label}")

        if self.blocks > 1:
            parameters.append(f"{self.blocks} blocks")

        return tuple(parameters)


def section_duration_seconds(section: WorkoutSection, work_seconds: int) -> int:
    if not section.exercises:
        return 0

    work_duration = sum(
        exercise.duration_seconds or work_seconds for exercise in section.exercises
    )
    exercise_rests = (
        max(section.exercise_count - 1, 0) * section.rest_between_exercises_seconds
    )
    one_round_duration = work_duration + exercise_rests
    round_rests = max(section.rounds - 1, 0) * section.rest_between_rounds_seconds
    return (one_round_duration * section.rounds) + round_rests


def sections_duration_seconds(
    sections: tuple[WorkoutSection, ...], work_seconds: int
) -> int:
    total_duration = 0
    for index, section in enumerate(sections):
        total_duration += section_duration_seconds(section, work_seconds)
        if index < len(sections) - 1:
            total_duration += section.rest_after_section_seconds
    return total_duration


def format_duration(seconds: int) -> str:
    minutes, remaining_seconds = divmod(seconds, 60)
    if remaining_seconds == 0:
        return f"{minutes} min"
    return f"{minutes}:{remaining_seconds:02d}"
