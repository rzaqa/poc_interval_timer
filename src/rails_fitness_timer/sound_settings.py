from __future__ import annotations

from dataclasses import dataclass, replace
from enum import Enum


@dataclass(frozen=True)
class SoundTimingSettings:
    start_preparation_seconds: int = 10
    preparation_countdown_seconds: int = 5
    final_countdown_seconds: int = 3
    rest_countdown_seconds: int = 5
    work_midpoint_enabled: bool = True


class SoundCue(str, Enum):
    PREPARATION_COUNTDOWN = "preparation_countdown"
    FINAL_COUNTDOWN = "final_countdown"
    REST_COUNTDOWN = "rest_countdown"
    WORK_MIDPOINT = "work_midpoint"
    FIRST_EXERCISE_START = "first_exercise_start"
    ROUND_START = "round_start"
    LAST_ROUND_START = "last_round_start"
    LAST_EXERCISE_START = "last_exercise_start"
    WORKOUT_COMPLETE = "workout_complete"
    WORKOUT_FANFARE = "workout_fanfare"


class SoundMode(str, Enum):
    BELL = "bell"
    NATIVE_SOUND = "native_sound"
    NATIVE_SOUND_SEQUENCE = "native_sound_sequence"
    VOICE = "voice"
    SILENT = "silent"


@dataclass(frozen=True)
class SoundEventSettings:
    enabled: bool = True
    mode: SoundMode = SoundMode.BELL
    native_sound_name: str | None = None
    native_sound_sequence: tuple[tuple[str, int], ...] = ()
    voice_message: str | None = None
    fallback_bell_pattern: tuple[int, ...] = (0,)


SOUND_TIMING = SoundTimingSettings()

AVAILABLE_NATIVE_SOUND_NAMES = (
    "Basso",
    "Blow",
    "Bottle",
    "Frog",
    "Funk",
    "Glass",
    "Hero",
    "Morse",
    "Ping",
    "Pop",
    "Purr",
    "Sosumi",
    "Submarine",
    "Tink",
)

AVAILABLE_VOICE_MESSAGES = (
    "Let's go",
    "Round started",
    "Last round",
    "Last exercise",
    "Halfway",
    "Rest ending",
    "Workout complete",
)

SOUND_EVENT_SETTINGS = {
    SoundCue.PREPARATION_COUNTDOWN: SoundEventSettings(
        mode=SoundMode.NATIVE_SOUND,
        native_sound_name="Ping",
    ),
    SoundCue.FINAL_COUNTDOWN: SoundEventSettings(
        mode=SoundMode.NATIVE_SOUND,
        native_sound_name="Bottle",
    ),
    SoundCue.REST_COUNTDOWN: SoundEventSettings(
        mode=SoundMode.NATIVE_SOUND,
        native_sound_name="Pop",
    ),
    SoundCue.WORK_MIDPOINT: SoundEventSettings(
        mode=SoundMode.NATIVE_SOUND,
        native_sound_name="Glass",
    ),
    SoundCue.FIRST_EXERCISE_START: SoundEventSettings(
        mode=SoundMode.VOICE,
        native_sound_name="Tink",
        voice_message="Let's go",
    ),
    SoundCue.ROUND_START: SoundEventSettings(
        mode=SoundMode.VOICE,
        native_sound_name="Funk",
        voice_message="Round started",
    ),
    SoundCue.LAST_ROUND_START: SoundEventSettings(
        mode=SoundMode.VOICE,
        native_sound_name="Morse",
        voice_message="Last round",
    ),
    SoundCue.LAST_EXERCISE_START: SoundEventSettings(
        mode=SoundMode.VOICE,
        native_sound_name="Submarine",
        voice_message="Last exercise",
    ),
    SoundCue.WORKOUT_COMPLETE: SoundEventSettings(
        mode=SoundMode.NATIVE_SOUND,
        native_sound_name="Hero",
        fallback_bell_pattern=(0, 220, 440),
    ),
    SoundCue.WORKOUT_FANFARE: SoundEventSettings(
        mode=SoundMode.NATIVE_SOUND_SEQUENCE,
        native_sound_sequence=(("Tink", 0), ("Glass", 260), ("Hero", 560)),
        fallback_bell_pattern=(0, 260, 520),
    ),
}


def sound_event_settings_for_cue(cue: SoundCue) -> SoundEventSettings:
    return SOUND_EVENT_SETTINGS[cue]


def update_sound_event_settings(
    cue: SoundCue, settings: SoundEventSettings
) -> SoundEventSettings:
    SOUND_EVENT_SETTINGS[cue] = settings
    return settings


def update_native_sound_for_cue(cue: SoundCue, sound_name: str) -> SoundEventSettings:
    settings = replace(
        sound_event_settings_for_cue(cue),
        enabled=True,
        mode=SoundMode.NATIVE_SOUND,
        native_sound_name=sound_name,
    )
    return update_sound_event_settings(cue, settings)


def update_sound_enabled(cue: SoundCue, enabled: bool) -> SoundEventSettings:
    settings = replace(sound_event_settings_for_cue(cue), enabled=enabled)
    return update_sound_event_settings(cue, settings)


VOICE_CUES_TO_PREPARE = tuple(
    cue
    for cue, settings in SOUND_EVENT_SETTINGS.items()
    if settings.enabled and settings.mode == SoundMode.VOICE and settings.voice_message
)
