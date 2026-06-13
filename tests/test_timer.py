import unittest

from rails_fitness_timer.templates import (
    DEFAULT_TEMPLATES,
    Exercise,
    TrainingCategory,
    TrainingType,
    WorkoutTemplate,
    format_duration,
)
from rails_fitness_timer.timer import (
    ActiveTimer,
    SoundCue,
    START_PREPARATION_SECONDS,
    TimerPhase,
    TimerSnapshot,
    active_duration_seconds,
    bell_pattern_for_sound_cue,
    build_timer_segments,
    format_clock,
    native_sound_name_for_sound_cue,
    native_sound_sequence_for_sound_cue,
    sound_cues_for_snapshot,
    voice_message_for_sound_cue,
)


class DefaultTemplateTest(unittest.TestCase):
    def test_first_prototype_contains_six_training_templates(self) -> None:
        self.assertEqual(len(DEFAULT_TEMPLATES), 6)

    def test_first_prototype_contains_expected_training_types(self) -> None:
        training_types = {template.training_type for template in DEFAULT_TEMPLATES}

        self.assertEqual(
            training_types,
            {
                TrainingType.HIIT,
                TrainingType.CIRCUIT,
                TrainingType.TABATA,
                TrainingType.EMOM,
                TrainingType.BOXING,
                TrainingType.MOBILITY,
            },
        )

    def test_each_default_template_has_exercises_and_purpose(self) -> None:
        for template in DEFAULT_TEMPLATES:
            with self.subTest(template=template.name):
                self.assertGreater(template.exercise_count, 0)
                self.assertTrue(template.purpose)

    def test_default_templates_have_expected_categories(self) -> None:
        categories = {
            template.name: template.category for template in DEFAULT_TEMPLATES
        }

        self.assertEqual(categories["Classic HIIT"], TrainingCategory.CARDIO)
        self.assertEqual(categories["Full-body Circuit"], TrainingCategory.STRENGTH)
        self.assertEqual(categories["Tabata Block"], TrainingCategory.CARDIO)
        self.assertEqual(categories["12-minute EMOM"], TrainingCategory.MIXED)
        self.assertEqual(categories["Boxing Rounds"], TrainingCategory.SKILL)
        self.assertEqual(categories["Mobility Reset"], TrainingCategory.RECOVERY)

    def test_templates_expose_display_ready_key_parameters(self) -> None:
        classic_hiit = DEFAULT_TEMPLATES[0]

        self.assertIn("40/20", classic_hiit.key_parameters)
        self.assertIn("5 exercises", classic_hiit.key_parameters)
        self.assertIn("4 rounds", classic_hiit.key_parameters)

    def test_format_duration_uses_minutes_when_exact(self) -> None:
        self.assertEqual(format_duration(300), "5 min")
        self.assertEqual(format_duration(95), "1:35")


class TimerTimelineTest(unittest.TestCase):
    def test_hiit_template_builds_expected_workout_segments(self) -> None:
        classic_hiit = DEFAULT_TEMPLATES[0]
        segments = build_timer_segments(classic_hiit)

        self.assertEqual(segments[0].phase, TimerPhase.PREPARE)
        self.assertEqual(segments[0].duration_seconds, START_PREPARATION_SECONDS)
        self.assertEqual(segments[1].phase, TimerPhase.WORK)
        self.assertNotIn(TimerPhase.WARMUP, {segment.phase for segment in segments})
        self.assertNotIn(TimerPhase.COOLDOWN, {segment.phase for segment in segments})
        self.assertEqual(
            sum(segment.phase == TimerPhase.WORK for segment in segments),
            classic_hiit.exercise_count * classic_hiit.rounds,
        )
        self.assertEqual(
            sum(segment.phase == TimerPhase.ROUND_REST for segment in segments),
            classic_hiit.rounds - 1,
        )

    def test_active_duration_matches_generated_timer_segments(self) -> None:
        classic_hiit = DEFAULT_TEMPLATES[0]
        segments = build_timer_segments(classic_hiit)

        self.assertEqual(
            active_duration_seconds(classic_hiit),
            sum(segment.duration_seconds for segment in segments),
        )
        self.assertLess(
            active_duration_seconds(classic_hiit),
            classic_hiit.estimated_duration_seconds,
        )

    def test_round_rest_segment_uses_template_value(self) -> None:
        template = WorkoutTemplate(
            name="Custom rest",
            category=TrainingCategory.STRENGTH,
            training_type=TrainingType.CIRCUIT,
            purpose="Test",
            work_seconds=1,
            rest_seconds=1,
            rounds=2,
            rest_between_rounds_seconds=17,
            exercises=(Exercise("Squat"),),
        )

        round_rests = [
            segment
            for segment in build_timer_segments(template)
            if segment.phase == TimerPhase.ROUND_REST
        ]

        self.assertEqual(len(round_rests), 1)
        self.assertEqual(round_rests[0].duration_seconds, 17)

    def test_timer_tick_moves_to_next_segment(self) -> None:
        template = WorkoutTemplate(
            name="Quick test",
            category=TrainingCategory.CARDIO,
            training_type=TrainingType.HIIT,
            purpose="Test",
            work_seconds=1,
            rest_seconds=1,
            rounds=1,
            exercises=(Exercise("Squat"), Exercise("Push-up")),
        )

        timer = ActiveTimer(template)

        timer.skip()
        self.assertEqual(timer.snapshot().title, "Squat")
        self.assertEqual(timer.tick().phase, TimerPhase.REST)
        self.assertEqual(timer.tick().title, "Push-up")
        self.assertTrue(timer.tick().is_complete)

    def test_format_clock_uses_timer_display_format(self) -> None:
        self.assertEqual(format_clock(0), "00:00")
        self.assertEqual(format_clock(65), "01:05")

    def test_preparation_seconds_before_final_countdown_have_unique_sound_cues(
        self,
    ) -> None:
        snapshot = TimerSnapshot(
            phase=TimerPhase.PREPARE,
            title="Get ready",
            seconds_remaining=5,
            round_number=0,
            total_rounds=1,
            segment_index=0,
            total_segments=1,
            segment_duration_seconds=START_PREPARATION_SECONDS,
            next_title="Squat",
        )

        self.assertIn(SoundCue.PREPARATION_COUNTDOWN, sound_cues_for_snapshot(snapshot))

    def test_preparation_final_three_seconds_do_not_use_final_countdown_cue(
        self,
    ) -> None:
        snapshot = TimerSnapshot(
            phase=TimerPhase.PREPARE,
            title="Get ready",
            seconds_remaining=3,
            round_number=0,
            total_rounds=1,
            segment_index=0,
            total_segments=1,
            segment_duration_seconds=START_PREPARATION_SECONDS,
            next_title="Squat",
        )

        self.assertEqual(sound_cues_for_snapshot(snapshot), ())

    def test_preparation_four_seconds_does_not_duplicate_sound_cues(self) -> None:
        snapshot = TimerSnapshot(
            phase=TimerPhase.PREPARE,
            title="Get ready",
            seconds_remaining=4,
            round_number=0,
            total_rounds=1,
            segment_index=0,
            total_segments=1,
            segment_duration_seconds=START_PREPARATION_SECONDS,
            next_title="Squat",
        )

        self.assertEqual(sound_cues_for_snapshot(snapshot), ())

    def test_last_three_seconds_have_sound_cues(self) -> None:
        snapshot = TimerSnapshot(
            phase=TimerPhase.REST,
            title="Rest",
            seconds_remaining=3,
            round_number=1,
            total_rounds=1,
            segment_index=2,
            total_segments=4,
            segment_duration_seconds=10,
            next_title="Push-up",
        )

        self.assertIn(SoundCue.FINAL_COUNTDOWN, sound_cues_for_snapshot(snapshot))

    def test_work_midpoint_has_sound_cue(self) -> None:
        snapshot = TimerSnapshot(
            phase=TimerPhase.WORK,
            title="Squat",
            seconds_remaining=5,
            round_number=1,
            total_rounds=1,
            segment_index=1,
            total_segments=4,
            segment_duration_seconds=10,
            next_title="Rest",
        )

        self.assertIn(SoundCue.WORK_MIDPOINT, sound_cues_for_snapshot(snapshot))

    def test_first_exercise_in_workout_has_lets_go_voice_cue(self) -> None:
        snapshot = TimerSnapshot(
            phase=TimerPhase.WORK,
            title="Squat",
            seconds_remaining=10,
            round_number=1,
            total_rounds=3,
            segment_index=1,
            total_segments=10,
            segment_duration_seconds=10,
            next_title="Rest",
            exercise_index=1,
            total_exercises=4,
        )

        self.assertEqual(
            sound_cues_for_snapshot(snapshot), (SoundCue.FIRST_EXERCISE_START,)
        )

    def test_first_exercise_in_later_round_has_round_start_voice_cue(self) -> None:
        snapshot = TimerSnapshot(
            phase=TimerPhase.WORK,
            title="Squat",
            seconds_remaining=10,
            round_number=2,
            total_rounds=3,
            segment_index=5,
            total_segments=10,
            segment_duration_seconds=10,
            next_title="Rest",
            exercise_index=1,
            total_exercises=4,
        )

        self.assertEqual(sound_cues_for_snapshot(snapshot), (SoundCue.ROUND_START,))

    def test_skip_to_first_exercise_exposes_start_voice_cue(self) -> None:
        template = WorkoutTemplate(
            name="Skip test",
            category=TrainingCategory.CARDIO,
            training_type=TrainingType.HIIT,
            purpose="Test",
            work_seconds=10,
            rest_seconds=5,
            rounds=2,
            exercises=(Exercise("Squat"), Exercise("Push-up")),
        )
        timer = ActiveTimer(template)

        snapshot = timer.skip()

        self.assertEqual(snapshot.title, "Squat")
        self.assertEqual(
            sound_cues_for_snapshot(snapshot), (SoundCue.FIRST_EXERCISE_START,)
        )

    def test_first_exercise_in_last_round_has_last_round_voice_cue(self) -> None:
        snapshot = TimerSnapshot(
            phase=TimerPhase.WORK,
            title="Squat",
            seconds_remaining=10,
            round_number=3,
            total_rounds=3,
            segment_index=8,
            total_segments=10,
            segment_duration_seconds=10,
            next_title="Rest",
            exercise_index=1,
            total_exercises=4,
        )

        self.assertEqual(
            sound_cues_for_snapshot(snapshot), (SoundCue.LAST_ROUND_START,)
        )

    def test_last_exercise_in_last_round_has_last_exercise_voice_cue(self) -> None:
        snapshot = TimerSnapshot(
            phase=TimerPhase.WORK,
            title="Burpees",
            seconds_remaining=10,
            round_number=3,
            total_rounds=3,
            segment_index=14,
            total_segments=16,
            segment_duration_seconds=10,
            next_title="Workout complete",
            exercise_index=4,
            total_exercises=4,
        )

        self.assertEqual(
            sound_cues_for_snapshot(snapshot), (SoundCue.LAST_EXERCISE_START,)
        )

    def test_later_exercises_do_not_repeat_round_start_voice_cue(self) -> None:
        snapshot = TimerSnapshot(
            phase=TimerPhase.WORK,
            title="Push-up",
            seconds_remaining=10,
            round_number=1,
            total_rounds=3,
            segment_index=3,
            total_segments=10,
            segment_duration_seconds=10,
            next_title="Rest",
            exercise_index=2,
            total_exercises=4,
        )

        self.assertEqual(sound_cues_for_snapshot(snapshot), ())

    def test_completed_workout_has_sound_cue(self) -> None:
        snapshot = TimerSnapshot(
            phase=TimerPhase.COMPLETE,
            title="Workout complete",
            seconds_remaining=0,
            round_number=1,
            total_rounds=1,
            segment_index=3,
            total_segments=3,
            segment_duration_seconds=0,
            next_title=None,
            is_complete=True,
        )

        self.assertEqual(
            sound_cues_for_snapshot(snapshot),
            (SoundCue.WORKOUT_COMPLETE, SoundCue.WORKOUT_FANFARE),
        )

    def test_final_countdown_uses_one_bell_per_second(self) -> None:
        self.assertEqual(bell_pattern_for_sound_cue(SoundCue.FINAL_COUNTDOWN), (0,))

    def test_work_midpoint_uses_one_bell(self) -> None:
        self.assertEqual(bell_pattern_for_sound_cue(SoundCue.WORK_MIDPOINT), (0,))

    def test_work_midpoint_uses_distinct_native_sound(self) -> None:
        self.assertEqual(
            native_sound_name_for_sound_cue(SoundCue.WORK_MIDPOINT), "Glass"
        )
        self.assertNotEqual(
            native_sound_name_for_sound_cue(SoundCue.WORK_MIDPOINT),
            native_sound_name_for_sound_cue(SoundCue.FINAL_COUNTDOWN),
        )

    def test_countdown_cues_use_native_sounds(self) -> None:
        self.assertEqual(
            native_sound_name_for_sound_cue(SoundCue.PREPARATION_COUNTDOWN), "Ping"
        )
        self.assertEqual(
            native_sound_name_for_sound_cue(SoundCue.FINAL_COUNTDOWN), "Bottle"
        )

    def test_round_start_cues_use_voice_messages(self) -> None:
        self.assertEqual(
            voice_message_for_sound_cue(SoundCue.FIRST_EXERCISE_START), "Let's go"
        )
        self.assertEqual(
            voice_message_for_sound_cue(SoundCue.ROUND_START), "Round started"
        )
        self.assertEqual(
            voice_message_for_sound_cue(SoundCue.LAST_ROUND_START), "Last round"
        )
        self.assertEqual(
            voice_message_for_sound_cue(SoundCue.LAST_EXERCISE_START),
            "Last exercise",
        )
        self.assertIsNone(voice_message_for_sound_cue(SoundCue.FINAL_COUNTDOWN))

    def test_completed_workout_uses_distinct_native_sound(self) -> None:
        self.assertEqual(
            native_sound_name_for_sound_cue(SoundCue.WORKOUT_COMPLETE), "Hero"
        )
        self.assertNotEqual(
            native_sound_name_for_sound_cue(SoundCue.WORKOUT_COMPLETE),
            native_sound_name_for_sound_cue(SoundCue.WORK_MIDPOINT),
        )

    def test_completed_workout_uses_soft_fanfare_sequence(self) -> None:
        self.assertEqual(
            native_sound_sequence_for_sound_cue(SoundCue.WORKOUT_FANFARE),
            (("Tink", 0), ("Glass", 260), ("Hero", 560)),
        )


if __name__ == "__main__":
    unittest.main()
