from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from rails_fitness_timer.sound_settings import (
    SOUND_EVENT_SETTINGS,
    SOUND_TIMING,
    SoundCue,
    SoundEventSettings,
    SoundMode,
    resolve_custom_sound_path,
)
from rails_fitness_timer.templates import WorkoutTemplate

START_PREPARATION_SECONDS = SOUND_TIMING.start_preparation_seconds
FINAL_COUNTDOWN_SECONDS = SOUND_TIMING.final_countdown_seconds
PREPARATION_BEEP_SECONDS = SOUND_TIMING.preparation_countdown_seconds


class TimerPhase(str, Enum):
    WARMUP = "Warm-up"
    PREPARE = "Prepare"
    WORK = "Work"
    REST = "Rest"
    ROUND_REST = "Round rest"
    SECTION_REST = "Section rest"
    COOLDOWN = "Cool-down"
    COMPLETE = "Complete"


@dataclass(frozen=True)
class TimerSegment:
    phase: TimerPhase
    duration_seconds: int
    title: str
    round_number: int = 0
    total_rounds: int = 0
    exercise_index: int = 0
    total_exercises: int = 0
    section_name: str = ""
    section_index: int = 0
    total_sections: int = 0


@dataclass(frozen=True)
class TimerSnapshot:
    phase: TimerPhase
    title: str
    seconds_remaining: int
    round_number: int
    total_rounds: int
    segment_index: int
    total_segments: int
    segment_duration_seconds: int
    next_title: str | None
    is_complete: bool = False
    exercise_index: int = 0
    total_exercises: int = 0
    section_name: str = ""
    section_index: int = 0
    total_sections: int = 0

    @property
    def progress(self) -> float:
        if self.total_segments == 0:
            return 1.0
        return min(self.segment_index / self.total_segments, 1.0)


class ActiveTimer:
    def __init__(self, template: WorkoutTemplate) -> None:
        self.template = template
        self.segments = build_timer_segments(template)
        self.segment_index = 0
        self.seconds_remaining = (
            self.segments[0].duration_seconds if self.segments else 0
        )

    @property
    def is_complete(self) -> bool:
        return self.segment_index >= len(self.segments)

    def snapshot(self) -> TimerSnapshot:
        if self.is_complete or not self.segments:
            return TimerSnapshot(
                phase=TimerPhase.COMPLETE,
                title="Workout complete",
                seconds_remaining=0,
                round_number=0,
                total_rounds=0,
                segment_index=len(self.segments),
                total_segments=len(self.segments),
                segment_duration_seconds=0,
                next_title=None,
                is_complete=True,
            )

        segment = self.segments[self.segment_index]
        next_title = (
            self.segments[self.segment_index + 1].title
            if self.segment_index + 1 < len(self.segments)
            else "Workout complete"
        )
        return TimerSnapshot(
            phase=segment.phase,
            title=segment.title,
            seconds_remaining=self.seconds_remaining,
            round_number=segment.round_number,
            total_rounds=segment.total_rounds,
            segment_index=self.segment_index,
            total_segments=len(self.segments),
            segment_duration_seconds=segment.duration_seconds,
            next_title=next_title,
            exercise_index=segment.exercise_index,
            total_exercises=segment.total_exercises,
            section_name=segment.section_name,
            section_index=segment.section_index,
            total_sections=segment.total_sections,
        )

    def tick(self) -> TimerSnapshot:
        if self.is_complete:
            return self.snapshot()

        self.seconds_remaining -= 1
        if self.seconds_remaining <= 0:
            self.skip()

        return self.snapshot()

    def skip(self) -> TimerSnapshot:
        if self.is_complete:
            return self.snapshot()

        self.segment_index += 1
        if not self.is_complete:
            self.seconds_remaining = self.segments[self.segment_index].duration_seconds

        return self.snapshot()

    def reset(self) -> TimerSnapshot:
        self.segment_index = 0
        self.seconds_remaining = (
            self.segments[0].duration_seconds if self.segments else 0
        )
        return self.snapshot()


def build_timer_segments(template: WorkoutTemplate) -> list[TimerSegment]:
    segments: list[TimerSegment] = []

    _append_segment(
        segments,
        TimerPhase.PREPARE,
        START_PREPARATION_SECONDS,
        "Get ready",
    )

    if template.sections:
        _append_section_rounds(segments, template)
    elif template.total_duration_seconds is not None:
        _append_total_duration_segments(segments, template)
    else:
        _append_exercise_rounds(segments, template)

    return segments


def active_duration_seconds(template: WorkoutTemplate) -> int:
    return sum(segment.duration_seconds for segment in build_timer_segments(template))


def _append_total_duration_segments(
    segments: list[TimerSegment], template: WorkoutTemplate
) -> None:
    if not template.exercises or template.interval_seconds is None:
        _append_segment(
            segments,
            TimerPhase.WORK,
            template.total_duration_seconds or 0,
            template.name,
            round_number=1,
        )
        return

    intervals = max(template.total_duration_seconds // template.interval_seconds, 1)
    for interval_index in range(intervals):
        exercise = template.exercises[interval_index % template.exercise_count]
        _append_segment(
            segments,
            TimerPhase.WORK,
            template.interval_seconds,
            exercise.name,
            round_number=interval_index + 1,
            exercise_index=(interval_index % template.exercise_count) + 1,
        )


def _append_exercise_rounds(
    segments: list[TimerSegment], template: WorkoutTemplate
) -> None:
    rest_between_exercises = template.rest_seconds or template.transition_seconds

    for round_number in range(1, template.rounds + 1):
        for exercise_index, exercise in enumerate(template.exercises, start=1):
            work_duration = exercise.duration_seconds or template.work_seconds
            _append_segment(
                segments,
                TimerPhase.WORK,
                work_duration,
                exercise.name,
                round_number=round_number,
                total_rounds=template.rounds,
                exercise_index=exercise_index,
                total_exercises=template.exercise_count,
            )

            is_last_exercise = exercise_index == template.exercise_count
            if not is_last_exercise:
                _append_segment(
                    segments,
                    TimerPhase.REST,
                    rest_between_exercises,
                    "Rest",
                    round_number=round_number,
                    total_rounds=template.rounds,
                    exercise_index=exercise_index,
                    total_exercises=template.exercise_count,
                )

        if round_number != template.rounds:
            _append_segment(
                segments,
                TimerPhase.ROUND_REST,
                template.rest_between_rounds_seconds,
                "Rest between rounds",
                round_number=round_number,
                total_rounds=template.rounds,
            )


def _append_section_rounds(
    segments: list[TimerSegment], template: WorkoutTemplate
) -> None:
    for section_index, section in enumerate(template.sections, start=1):
        for round_number in range(1, section.rounds + 1):
            for exercise_index, exercise in enumerate(section.exercises, start=1):
                work_duration = exercise.duration_seconds or template.work_seconds
                _append_segment(
                    segments,
                    TimerPhase.WORK,
                    work_duration,
                    exercise.name,
                    round_number=round_number,
                    total_rounds=section.rounds,
                    exercise_index=exercise_index,
                    total_exercises=section.exercise_count,
                    section_name=section.name,
                    section_index=section_index,
                    total_sections=template.section_count,
                )

                if exercise_index != section.exercise_count:
                    _append_segment(
                        segments,
                        TimerPhase.REST,
                        section.rest_between_exercises_seconds,
                        "Rest",
                        round_number=round_number,
                        total_rounds=section.rounds,
                        exercise_index=exercise_index,
                        total_exercises=section.exercise_count,
                        section_name=section.name,
                        section_index=section_index,
                        total_sections=template.section_count,
                    )

            if round_number != section.rounds:
                _append_segment(
                    segments,
                    TimerPhase.ROUND_REST,
                    section.rest_between_rounds_seconds,
                    "Rest between rounds",
                    round_number=round_number,
                    total_rounds=section.rounds,
                    section_name=section.name,
                    section_index=section_index,
                    total_sections=template.section_count,
                )

        if section_index != template.section_count:
            _append_segment(
                segments,
                TimerPhase.SECTION_REST,
                section.rest_after_section_seconds,
                f"Rest after {section.name}",
                section_name=section.name,
                section_index=section_index,
                total_sections=template.section_count,
            )


def _append_segment(
    segments: list[TimerSegment],
    phase: TimerPhase,
    duration_seconds: int,
    title: str,
    round_number: int = 0,
    total_rounds: int = 0,
    exercise_index: int = 0,
    total_exercises: int = 0,
    section_name: str = "",
    section_index: int = 0,
    total_sections: int = 0,
) -> None:
    if duration_seconds <= 0:
        return
    segments.append(
        TimerSegment(
            phase=phase,
            duration_seconds=duration_seconds,
            title=title,
            round_number=round_number,
            total_rounds=total_rounds,
            exercise_index=exercise_index,
            total_exercises=total_exercises,
            section_name=section_name,
            section_index=section_index,
            total_sections=total_sections,
        )
    )


def format_clock(seconds: int) -> str:
    minutes, remaining_seconds = divmod(max(seconds, 0), 60)
    return f"{minutes:02d}:{remaining_seconds:02d}"


def sound_cues_for_snapshot(snapshot: TimerSnapshot) -> tuple[SoundCue, ...]:
    if snapshot.is_complete:
        return _enabled_sound_cues(
            SoundCue.WORKOUT_COMPLETE,
            SoundCue.WORKOUT_FANFARE,
        )

    if snapshot.phase == TimerPhase.PREPARE and snapshot.segment_index == 0:
        if snapshot.seconds_remaining == START_PREPARATION_SECONDS:
            return _enabled_sound_cues(SoundCue.PREPARATION_START)
        return ()

    is_work_segment_start = (
        snapshot.phase == TimerPhase.WORK
        and snapshot.seconds_remaining == snapshot.segment_duration_seconds
    )
    if is_work_segment_start:
        is_last_round = snapshot.round_number == snapshot.total_rounds
        is_last_section = (
            snapshot.total_sections == 0
            or snapshot.section_index == snapshot.total_sections
        )
        is_first_exercise = snapshot.exercise_index == 1
        is_last_exercise = (
            snapshot.total_exercises > 1
            and snapshot.exercise_index == snapshot.total_exercises
        )

        if snapshot.segment_index == 1 and is_first_exercise:
            return _enabled_sound_cues(SoundCue.FIRST_EXERCISE_START)
        if is_last_section and is_last_round and is_last_exercise:
            return _enabled_sound_cues(SoundCue.LAST_EXERCISE_START)
        if is_first_exercise:
            if is_last_round:
                return _enabled_sound_cues(SoundCue.LAST_ROUND_START)
            return _enabled_sound_cues(SoundCue.ROUND_START)

    if snapshot.phase in {
        TimerPhase.REST,
        TimerPhase.ROUND_REST,
        TimerPhase.SECTION_REST,
    } and _countdown_cue_should_play(
        SoundCue.REST_COUNTDOWN,
        snapshot.seconds_remaining,
        SOUND_TIMING.rest_countdown_seconds,
    ):
        return _enabled_sound_cues(SoundCue.REST_COUNTDOWN)

    if snapshot.phase == TimerPhase.WORK and _countdown_cue_should_play(
        SoundCue.FINAL_COUNTDOWN,
        snapshot.seconds_remaining,
        FINAL_COUNTDOWN_SECONDS,
    ):
        return _enabled_sound_cues(SoundCue.FINAL_COUNTDOWN)

    midpoint = snapshot.segment_duration_seconds // 2
    if (
        snapshot.phase == TimerPhase.WORK
        and SOUND_TIMING.work_midpoint_enabled
        and midpoint > FINAL_COUNTDOWN_SECONDS
        and snapshot.seconds_remaining == midpoint
    ):
        return _enabled_sound_cues(SoundCue.WORK_MIDPOINT)

    return ()


def resume_sound_cues_for_snapshot(snapshot: TimerSnapshot) -> tuple[SoundCue, ...]:
    if snapshot.is_complete:
        return ()

    if snapshot.phase == TimerPhase.PREPARE and snapshot.segment_index == 0:
        if snapshot.seconds_remaining > 0:
            return _enabled_sound_cues(SoundCue.PREPARATION_START)

    if (
        snapshot.phase
        in {
            TimerPhase.REST,
            TimerPhase.ROUND_REST,
            TimerPhase.SECTION_REST,
        }
        and 0 < snapshot.seconds_remaining <= SOUND_TIMING.rest_countdown_seconds
    ):
        return _enabled_sound_cues(SoundCue.REST_COUNTDOWN)

    if snapshot.phase == TimerPhase.WORK and 0 < snapshot.seconds_remaining <= (
        FINAL_COUNTDOWN_SECONDS
    ):
        return _enabled_sound_cues(SoundCue.FINAL_COUNTDOWN)

    return sound_cues_for_snapshot(snapshot)


def transition_sound_cues_for_snapshots(
    previous_snapshot: TimerSnapshot, current_snapshot: TimerSnapshot
) -> tuple[SoundCue, ...]:
    if (
        previous_snapshot.phase == TimerPhase.WORK
        and current_snapshot.phase
        in {TimerPhase.REST, TimerPhase.ROUND_REST, TimerPhase.SECTION_REST}
        and current_snapshot.seconds_remaining > SOUND_TIMING.rest_countdown_seconds
    ):
        return _enabled_sound_cues(SoundCue.EXERCISE_COMPLETE)

    return ()


def sound_event_settings_for_cue(cue: SoundCue) -> SoundEventSettings:
    return SOUND_EVENT_SETTINGS[cue]


def sound_cue_enabled(cue: SoundCue) -> bool:
    settings = sound_event_settings_for_cue(cue)
    return settings.enabled and settings.mode != SoundMode.SILENT


def _enabled_sound_cues(*cues: SoundCue) -> tuple[SoundCue, ...]:
    return tuple(cue for cue in cues if sound_cue_enabled(cue))


def _countdown_cue_should_play(
    cue: SoundCue, seconds_remaining: int, countdown_seconds: int
) -> bool:
    if not 0 < seconds_remaining <= countdown_seconds:
        return False

    settings = sound_event_settings_for_cue(cue)
    if settings.mode == SoundMode.CUSTOM_FILE:
        return seconds_remaining == countdown_seconds

    return True


def bell_pattern_for_sound_cue(cue: SoundCue) -> tuple[int, ...]:
    return sound_event_settings_for_cue(cue).fallback_bell_pattern


def native_sound_name_for_sound_cue(cue: SoundCue) -> str | None:
    settings = sound_event_settings_for_cue(cue)
    if not settings.enabled or settings.mode != SoundMode.NATIVE_SOUND:
        return None
    return settings.native_sound_name


def custom_sound_path_for_sound_cue(cue: SoundCue) -> Path | None:
    settings = sound_event_settings_for_cue(cue)
    if not settings.enabled or settings.mode != SoundMode.CUSTOM_FILE:
        return None
    return resolve_custom_sound_path(settings.custom_sound_path)


def custom_sound_volume_for_sound_cue(cue: SoundCue) -> str | None:
    settings = sound_event_settings_for_cue(cue)
    if not settings.enabled or settings.mode != SoundMode.CUSTOM_FILE:
        return None
    return settings.custom_sound_volume


def native_sound_sequence_for_sound_cue(cue: SoundCue) -> tuple[tuple[str, int], ...]:
    settings = sound_event_settings_for_cue(cue)
    if not settings.enabled or settings.mode != SoundMode.NATIVE_SOUND_SEQUENCE:
        return ()
    return settings.native_sound_sequence


def voice_message_for_sound_cue(cue: SoundCue) -> str | None:
    settings = sound_event_settings_for_cue(cue)
    if not settings.enabled or settings.mode != SoundMode.VOICE:
        return None
    return settings.voice_message
