from __future__ import annotations

from dataclasses import dataclass, replace
from enum import Enum
from pathlib import Path


@dataclass(frozen=True)
class SoundTimingSettings:
    start_preparation_seconds: int = 10
    preparation_countdown_seconds: int = 10
    final_countdown_seconds: int = 3
    rest_countdown_seconds: int = 10
    work_midpoint_enabled: bool = True


class SoundCue(str, Enum):
    PREPARATION_START = "preparation_start"
    PREPARATION_COUNTDOWN = "preparation_countdown"
    PREPARATION_FINAL_COUNTDOWN = "preparation_final_countdown"
    FINAL_COUNTDOWN = "final_countdown"
    REST_COUNTDOWN = "rest_countdown"
    WORK_MIDPOINT = "work_midpoint"
    EXERCISE_COMPLETE = "exercise_complete"
    FIRST_EXERCISE_START = "first_exercise_start"
    ROUND_START = "round_start"
    LAST_ROUND_START = "last_round_start"
    LAST_EXERCISE_START = "last_exercise_start"
    WORKOUT_COMPLETE = "workout_complete"
    WORKOUT_FANFARE = "workout_fanfare"


class SoundMode(str, Enum):
    BELL = "bell"
    CUSTOM_FILE = "custom_file"
    NATIVE_SOUND = "native_sound"
    NATIVE_SOUND_SEQUENCE = "native_sound_sequence"
    VOICE = "voice"
    SILENT = "silent"


@dataclass(frozen=True)
class SoundEventSettings:
    enabled: bool = True
    mode: SoundMode = SoundMode.BELL
    custom_sound_path: str | None = None
    custom_sound_volume: str | None = None
    native_sound_name: str | None = None
    native_sound_sequence: tuple[tuple[str, int], ...] = ()
    voice_message: str | None = None
    fallback_bell_pattern: tuple[int, ...] = (0,)


SOUND_TIMING = SoundTimingSettings()

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SELECTED_SOUND_DIR = PROJECT_ROOT / "temp" / "sounds" / "selected"
SUPPORTED_CUSTOM_SOUND_EXTENSIONS = (".aif", ".aiff", ".mp3", ".wav")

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
    SoundCue.PREPARATION_START: SoundEventSettings(
        mode=SoundMode.CUSTOM_FILE,
        custom_sound_path="temp/sounds/selected/ten_seconds_countdown_start.wav",
        fallback_bell_pattern=(0,),
    ),
    SoundCue.PREPARATION_COUNTDOWN: SoundEventSettings(
        enabled=False,
        mode=SoundMode.CUSTOM_FILE,
        custom_sound_path="temp/sounds/selected/ten_seconds_countdown_start.wav",
        fallback_bell_pattern=(0,),
    ),
    SoundCue.PREPARATION_FINAL_COUNTDOWN: SoundEventSettings(
        enabled=False,
        mode=SoundMode.CUSTOM_FILE,
        custom_sound_path="temp/sounds/selected/ten_seconds_countdown_start.wav",
        fallback_bell_pattern=(0, 90),
    ),
    SoundCue.FINAL_COUNTDOWN: SoundEventSettings(
        mode=SoundMode.CUSTOM_FILE,
        custom_sound_path="temp/sounds/selected/three_seconds_and_final_beep.mp3",
        custom_sound_volume="2.8",
        fallback_bell_pattern=(0, 90),
    ),
    SoundCue.REST_COUNTDOWN: SoundEventSettings(
        mode=SoundMode.CUSTOM_FILE,
        custom_sound_path="temp/sounds/selected/ten_seconds_countdown_start.wav",
        fallback_bell_pattern=(0, 120),
    ),
    SoundCue.WORK_MIDPOINT: SoundEventSettings(
        mode=SoundMode.NATIVE_SOUND,
        native_sound_name="Glass",
    ),
    SoundCue.EXERCISE_COMPLETE: SoundEventSettings(
        mode=SoundMode.CUSTOM_FILE,
        custom_sound_path="temp/sounds/selected/three_seconds-beep.mp3",
        custom_sound_volume="2.4",
        fallback_bell_pattern=(0,),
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
        mode=SoundMode.CUSTOM_FILE,
        custom_sound_path="temp/sounds/selected/soft_finish_chime.wav",
        fallback_bell_pattern=(0, 220, 440),
    ),
    SoundCue.WORKOUT_FANFARE: SoundEventSettings(
        enabled=False,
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
        custom_sound_path=None,
        custom_sound_volume=None,
        native_sound_name=sound_name,
    )
    return update_sound_event_settings(cue, settings)


def update_custom_sound_for_cue(cue: SoundCue, sound_path: str) -> SoundEventSettings:
    settings = replace(
        sound_event_settings_for_cue(cue),
        enabled=True,
        mode=SoundMode.CUSTOM_FILE,
        custom_sound_path=sound_path,
        native_sound_name=None,
        native_sound_sequence=(),
    )
    return update_sound_event_settings(cue, settings)


def update_sound_enabled(cue: SoundCue, enabled: bool) -> SoundEventSettings:
    settings = replace(sound_event_settings_for_cue(cue), enabled=enabled)
    return update_sound_event_settings(cue, settings)


def selected_custom_sound_files() -> tuple[Path, ...]:
    if not SELECTED_SOUND_DIR.exists():
        return ()
    return tuple(
        sorted(
            path
            for path in SELECTED_SOUND_DIR.iterdir()
            if path.is_file()
            and path.suffix.lower() in SUPPORTED_CUSTOM_SOUND_EXTENSIONS
        )
    )


def project_relative_sound_path(sound_path: Path) -> str:
    try:
        return sound_path.resolve().relative_to(PROJECT_ROOT).as_posix()
    except ValueError:
        return sound_path.as_posix()


def resolve_custom_sound_path(sound_path: str | None) -> Path | None:
    if not sound_path:
        return None
    path = Path(sound_path)
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    return path


VOICE_CUES_TO_PREPARE = tuple(
    cue
    for cue, settings in SOUND_EVENT_SETTINGS.items()
    if settings.enabled and settings.mode == SoundMode.VOICE and settings.voice_message
)
