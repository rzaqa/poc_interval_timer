from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from rails_fitness_timer.templates import WorkoutTemplate

START_PREPARATION_SECONDS = 10
FINAL_COUNTDOWN_SECONDS = 3
PREPARATION_BEEP_SECONDS = 5


class TimerPhase(str, Enum):
    WARMUP = "Warm-up"
    PREPARE = "Prepare"
    WORK = "Work"
    REST = "Rest"
    ROUND_REST = "Round rest"
    COOLDOWN = "Cool-down"
    COMPLETE = "Complete"


class SoundCue(str, Enum):
    PREPARATION_COUNTDOWN = "preparation_countdown"
    FINAL_COUNTDOWN = "final_countdown"
    WORK_MIDPOINT = "work_midpoint"
    FIRST_EXERCISE_START = "first_exercise_start"
    ROUND_START = "round_start"
    LAST_ROUND_START = "last_round_start"
    LAST_EXERCISE_START = "last_exercise_start"
    WORKOUT_COMPLETE = "workout_complete"
    WORKOUT_FANFARE = "workout_fanfare"


SOUND_CUE_BELL_PATTERNS = {
    SoundCue.PREPARATION_COUNTDOWN: (0,),
    SoundCue.FINAL_COUNTDOWN: (0,),
    SoundCue.WORK_MIDPOINT: (0,),
    SoundCue.FIRST_EXERCISE_START: (0,),
    SoundCue.ROUND_START: (0,),
    SoundCue.LAST_ROUND_START: (0,),
    SoundCue.LAST_EXERCISE_START: (0,),
    SoundCue.WORKOUT_COMPLETE: (0, 220, 440),
    SoundCue.WORKOUT_FANFARE: (0, 260, 520),
}
NATIVE_SOUND_NAMES = {
    SoundCue.PREPARATION_COUNTDOWN: "Ping",
    SoundCue.FINAL_COUNTDOWN: "Bottle",
    SoundCue.WORK_MIDPOINT: "Glass",
    SoundCue.WORKOUT_COMPLETE: "Hero",
}
NATIVE_SOUND_SEQUENCES = {
    SoundCue.WORKOUT_FANFARE: (("Tink", 0), ("Glass", 260), ("Hero", 560)),
}
VOICE_CUE_MESSAGES = {
    SoundCue.FIRST_EXERCISE_START: "Let's go",
    SoundCue.ROUND_START: "Round started",
    SoundCue.LAST_ROUND_START: "Last round",
    SoundCue.LAST_EXERCISE_START: "Last exercise",
}


@dataclass(frozen=True)
class TimerSegment:
    phase: TimerPhase
    duration_seconds: int
    title: str
    round_number: int = 0
    exercise_index: int = 0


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
                round_number=self.template.rounds,
                total_rounds=self.template.rounds,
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
            total_rounds=self.template.rounds,
            segment_index=self.segment_index,
            total_segments=len(self.segments),
            segment_duration_seconds=segment.duration_seconds,
            next_title=next_title,
            exercise_index=segment.exercise_index,
            total_exercises=self.template.exercise_count,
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

    if template.total_duration_seconds is not None:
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
                exercise_index=exercise_index,
            )

            is_last_exercise = exercise_index == template.exercise_count
            if not is_last_exercise:
                _append_segment(
                    segments,
                    TimerPhase.REST,
                    rest_between_exercises,
                    "Rest",
                    round_number=round_number,
                    exercise_index=exercise_index,
                )

        if round_number != template.rounds:
            _append_segment(
                segments,
                TimerPhase.ROUND_REST,
                template.rest_between_rounds_seconds,
                "Rest between rounds",
                round_number=round_number,
            )


def _append_segment(
    segments: list[TimerSegment],
    phase: TimerPhase,
    duration_seconds: int,
    title: str,
    round_number: int = 0,
    exercise_index: int = 0,
) -> None:
    if duration_seconds <= 0:
        return
    segments.append(
        TimerSegment(
            phase=phase,
            duration_seconds=duration_seconds,
            title=title,
            round_number=round_number,
            exercise_index=exercise_index,
        )
    )


def format_clock(seconds: int) -> str:
    minutes, remaining_seconds = divmod(max(seconds, 0), 60)
    return f"{minutes:02d}:{remaining_seconds:02d}"


def sound_cues_for_snapshot(snapshot: TimerSnapshot) -> tuple[SoundCue, ...]:
    if snapshot.is_complete:
        return (SoundCue.WORKOUT_COMPLETE, SoundCue.WORKOUT_FANFARE)

    if snapshot.phase == TimerPhase.PREPARE and snapshot.segment_index == 0:
        if snapshot.seconds_remaining == PREPARATION_BEEP_SECONDS:
            return (SoundCue.PREPARATION_COUNTDOWN,)
        return ()

    is_work_segment_start = (
        snapshot.phase == TimerPhase.WORK
        and snapshot.seconds_remaining == snapshot.segment_duration_seconds
    )
    if is_work_segment_start:
        is_last_round = snapshot.round_number == snapshot.total_rounds
        is_first_round = snapshot.round_number == 1
        is_first_exercise = snapshot.exercise_index == 1
        is_last_exercise = (
            snapshot.total_exercises > 1
            and snapshot.exercise_index == snapshot.total_exercises
        )

        if is_first_round and is_first_exercise:
            return (SoundCue.FIRST_EXERCISE_START,)
        if is_last_round and is_last_exercise:
            return (SoundCue.LAST_EXERCISE_START,)
        if is_first_exercise:
            if is_last_round:
                return (SoundCue.LAST_ROUND_START,)
            return (SoundCue.ROUND_START,)

    if 0 < snapshot.seconds_remaining <= FINAL_COUNTDOWN_SECONDS:
        return (SoundCue.FINAL_COUNTDOWN,)

    midpoint = snapshot.segment_duration_seconds // 2
    if (
        snapshot.phase == TimerPhase.WORK
        and midpoint > FINAL_COUNTDOWN_SECONDS
        and snapshot.seconds_remaining == midpoint
    ):
        return (SoundCue.WORK_MIDPOINT,)

    return ()


def bell_pattern_for_sound_cue(cue: SoundCue) -> tuple[int, ...]:
    return SOUND_CUE_BELL_PATTERNS[cue]


def native_sound_name_for_sound_cue(cue: SoundCue) -> str | None:
    return NATIVE_SOUND_NAMES.get(cue)


def native_sound_sequence_for_sound_cue(cue: SoundCue) -> tuple[tuple[str, int], ...]:
    return NATIVE_SOUND_SEQUENCES.get(cue, ())


def voice_message_for_sound_cue(cue: SoundCue) -> str | None:
    return VOICE_CUE_MESSAGES.get(cue)
