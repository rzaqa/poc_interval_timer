from __future__ import annotations

from rails_fitness_timer.templates.cardio import TEMPLATES as CARDIO_TEMPLATES
from rails_fitness_timer.templates.mixed import TEMPLATES as MIXED_TEMPLATES
from rails_fitness_timer.templates.models import (
    Exercise,
    IntensityTarget,
    TrainingCategory,
    TrainingType,
    WorkoutSection,
    WorkoutTemplate,
    WorkoutTimeSettings,
    format_duration,
    section_duration_seconds,
    sections_duration_seconds,
)
from rails_fitness_timer.templates.recovery import TEMPLATES as RECOVERY_TEMPLATES
from rails_fitness_timer.templates.skill import TEMPLATES as SKILL_TEMPLATES
from rails_fitness_timer.templates.strength import TEMPLATES as STRENGTH_TEMPLATES


DEFAULT_TEMPLATES: tuple[WorkoutTemplate, ...] = (
    *CARDIO_TEMPLATES,
    *STRENGTH_TEMPLATES,
    *MIXED_TEMPLATES,
    *SKILL_TEMPLATES,
    *RECOVERY_TEMPLATES,
)


def get_default_templates() -> tuple[WorkoutTemplate, ...]:
    return DEFAULT_TEMPLATES


__all__ = (
    "DEFAULT_TEMPLATES",
    "Exercise",
    "IntensityTarget",
    "TrainingCategory",
    "TrainingType",
    "WorkoutSection",
    "WorkoutTemplate",
    "WorkoutTimeSettings",
    "format_duration",
    "get_default_templates",
    "section_duration_seconds",
    "sections_duration_seconds",
)
