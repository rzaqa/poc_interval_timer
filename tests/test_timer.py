import unittest

from rails_fitness_timer.sound_settings import (
    SOUND_EVENT_SETTINGS,
    SOUND_TIMING,
    VOICE_CUES_TO_PREPARE,
    SoundMode,
    update_custom_sound_for_cue,
    update_native_sound_for_cue,
    update_sound_enabled,
    update_sound_event_settings,
)
from rails_fitness_timer.templates import (
    DEFAULT_TEMPLATES,
    Exercise,
    TrainingCategory,
    TrainingType,
    WorkoutSection,
    WorkoutTemplate,
    WorkoutTimeSettings,
    format_duration,
)
from rails_fitness_timer.templates.cardio import TEMPLATES as CARDIO_TEMPLATES
from rails_fitness_timer.templates.mixed import TEMPLATES as MIXED_TEMPLATES
from rails_fitness_timer.templates.recovery import TEMPLATES as RECOVERY_TEMPLATES
from rails_fitness_timer.templates.skill import TEMPLATES as SKILL_TEMPLATES
from rails_fitness_timer.templates.strength import TEMPLATES as STRENGTH_TEMPLATES
from rails_fitness_timer.time_settings import HIIT_LINEAR_TIME_SETTINGS
from rails_fitness_timer.timer import (
    ActiveTimer,
    SoundCue,
    START_PREPARATION_SECONDS,
    TimerPhase,
    TimerSnapshot,
    active_duration_seconds,
    bell_pattern_for_sound_cue,
    build_timer_segments,
    custom_sound_path_for_sound_cue,
    custom_sound_volume_for_sound_cue,
    format_clock,
    native_sound_name_for_sound_cue,
    native_sound_sequence_for_sound_cue,
    resume_sound_cues_for_snapshot,
    sound_cue_enabled,
    sound_cues_for_snapshot,
    sound_event_settings_for_cue,
    transition_sound_cues_for_snapshots,
    voice_message_for_sound_cue,
)
from rails_fitness_timer.ui.screens.active_timer import render_active_timer
from rails_fitness_timer.ui.screens.sound_settings import (
    SELECTABLE_NATIVE_SOUNDS,
    SOUND_SETTING_EVENTS,
    render_sound_settings,
)
from rails_fitness_timer.ui.screens.workout_results import render_workout_results
from rails_fitness_timer.ui.theme import PHASE_COLORS


class DefaultTemplateTest(unittest.TestCase):
    def test_first_prototype_contains_seven_training_templates(self) -> None:
        self.assertEqual(len(DEFAULT_TEMPLATES), 7)

    def test_first_prototype_contains_expected_training_types(self) -> None:
        training_types = {template.training_type for template in DEFAULT_TEMPLATES}

        self.assertEqual(
            training_types,
            {
                TrainingType.HIIT,
                TrainingType.CLASSIC_INTERVAL,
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

        self.assertEqual(
            categories["Classical Interval Training"], TrainingCategory.CARDIO
        )
        self.assertEqual(categories["HIIT Linear"], TrainingCategory.CARDIO)
        self.assertEqual(categories["Full-body Circuit"], TrainingCategory.STRENGTH)
        self.assertEqual(categories["Tabata Block"], TrainingCategory.CARDIO)
        self.assertEqual(categories["12-minute EMOM"], TrainingCategory.MIXED)
        self.assertEqual(categories["Boxing Rounds"], TrainingCategory.SKILL)
        self.assertEqual(categories["Mobility Reset"], TrainingCategory.RECOVERY)

    def test_templates_expose_display_ready_key_parameters(self) -> None:
        classic_hiit = next(
            template for template in DEFAULT_TEMPLATES if template.name == "HIIT Linear"
        )

        self.assertIn("40/20", classic_hiit.key_parameters)
        self.assertIn("8 exercises", classic_hiit.key_parameters)
        self.assertIn("2 lines", classic_hiit.key_parameters)
        self.assertIn("4 rounds", classic_hiit.key_parameters)

    def test_classical_interval_template_is_not_section_based(self) -> None:
        classic_interval = next(
            template
            for template in DEFAULT_TEMPLATES
            if template.name == "Classical Interval Training"
        )

        self.assertEqual(classic_interval.training_type, TrainingType.CLASSIC_INTERVAL)
        self.assertEqual(classic_interval.sections, ())

    def test_default_templates_are_grouped_by_category_modules(self) -> None:
        grouped_templates = (
            *CARDIO_TEMPLATES,
            *STRENGTH_TEMPLATES,
            *MIXED_TEMPLATES,
            *SKILL_TEMPLATES,
            *RECOVERY_TEMPLATES,
        )

        self.assertEqual(DEFAULT_TEMPLATES, grouped_templates)

    def test_templates_import_dedicated_time_settings(self) -> None:
        hiit_linear = next(
            template for template in DEFAULT_TEMPLATES if template.name == "HIIT Linear"
        )

        self.assertIs(hiit_linear.time_settings, HIIT_LINEAR_TIME_SETTINGS)
        self.assertEqual(hiit_linear.work_seconds, 40)
        self.assertEqual(hiit_linear.rest_seconds, 20)

    def test_format_duration_uses_minutes_when_exact(self) -> None:
        self.assertEqual(format_duration(300), "5 min")
        self.assertEqual(format_duration(95), "1:35")


class UIStructureTest(unittest.TestCase):
    def test_active_timer_and_results_screens_are_extracted(self) -> None:
        self.assertTrue(callable(render_active_timer))
        self.assertTrue(callable(render_sound_settings))
        self.assertTrue(callable(render_workout_results))
        self.assertEqual(PHASE_COLORS[TimerPhase.WORK], "#39D98A")

    def test_sound_settings_screen_exposes_main_sound_events(self) -> None:
        configured_cues = {cue for cue, _title, _subtitle in SOUND_SETTING_EVENTS}

        self.assertGreaterEqual(len(SELECTABLE_NATIVE_SOUNDS), 5)
        self.assertEqual(len(SOUND_SETTING_EVENTS), 10)
        self.assertIn(SoundCue.PREPARATION_START, configured_cues)
        self.assertIn(SoundCue.EXERCISE_COMPLETE, configured_cues)
        self.assertIn(SoundCue.FINAL_COUNTDOWN, configured_cues)
        self.assertIn(SoundCue.WORK_MIDPOINT, configured_cues)
        self.assertIn(SoundCue.WORKOUT_COMPLETE, configured_cues)


class TimerTimelineTest(unittest.TestCase):
    def test_hiit_template_builds_expected_workout_segments(self) -> None:
        classic_hiit = next(
            template for template in DEFAULT_TEMPLATES if template.name == "HIIT Linear"
        )
        segments = build_timer_segments(classic_hiit)

        self.assertEqual(segments[0].phase, TimerPhase.PREPARE)
        self.assertEqual(segments[0].duration_seconds, START_PREPARATION_SECONDS)
        self.assertEqual(segments[1].phase, TimerPhase.WORK)
        self.assertNotIn(TimerPhase.WARMUP, {segment.phase for segment in segments})
        self.assertNotIn(TimerPhase.COOLDOWN, {segment.phase for segment in segments})
        self.assertEqual(
            sum(segment.phase == TimerPhase.WORK for segment in segments),
            sum(
                section.exercise_count * section.rounds
                for section in classic_hiit.sections
            ),
        )
        self.assertEqual(
            sum(segment.phase == TimerPhase.ROUND_REST for segment in segments),
            sum(max(section.rounds - 1, 0) for section in classic_hiit.sections),
        )

    def test_active_duration_matches_generated_timer_segments(self) -> None:
        classic_hiit = next(
            template for template in DEFAULT_TEMPLATES if template.name == "HIIT Linear"
        )
        segments = build_timer_segments(classic_hiit)

        self.assertEqual(
            active_duration_seconds(classic_hiit),
            sum(segment.duration_seconds for segment in segments),
        )
        self.assertLess(
            active_duration_seconds(classic_hiit),
            classic_hiit.estimated_duration_seconds,
        )

    def test_circuit_sections_build_station_rest_segments(self) -> None:
        template = WorkoutTemplate(
            name="Station test",
            category=TrainingCategory.STRENGTH,
            training_type=TrainingType.CIRCUIT,
            purpose="Test",
            time_settings=WorkoutTimeSettings(work_seconds=20),
            sections=(
                WorkoutSection(
                    name="Station 1",
                    rounds=2,
                    rest_between_exercises_seconds=5,
                    rest_between_rounds_seconds=10,
                    rest_after_section_seconds=60,
                    exercises=(Exercise("Squat"), Exercise("Push-up")),
                ),
                WorkoutSection(
                    name="Station 2",
                    rounds=1,
                    rest_between_exercises_seconds=5,
                    rest_between_rounds_seconds=10,
                    exercises=(Exercise("Lunge"), Exercise("Plank")),
                ),
            ),
        )

        segments = build_timer_segments(template)

        self.assertEqual(
            sum(segment.phase == TimerPhase.WORK for segment in segments),
            6,
        )
        self.assertEqual(
            [
                segment.duration_seconds
                for segment in segments
                if segment.phase == TimerPhase.SECTION_REST
            ],
            [60],
        )
        self.assertEqual(active_duration_seconds(template), 215)

    def test_section_segments_expose_section_context(self) -> None:
        template = WorkoutTemplate(
            name="Line test",
            category=TrainingCategory.CARDIO,
            training_type=TrainingType.HIIT,
            purpose="Test",
            time_settings=WorkoutTimeSettings(work_seconds=15),
            sections=(
                WorkoutSection(
                    name="Line 1",
                    rounds=1,
                    exercises=(Exercise("Burpee"), Exercise("Sprint")),
                ),
            ),
        )

        timer = ActiveTimer(template)
        snapshot = timer.skip()

        self.assertEqual(snapshot.section_name, "Line 1")
        self.assertEqual(snapshot.section_index, 1)
        self.assertEqual(snapshot.total_sections, 1)
        self.assertEqual(snapshot.total_exercises, 2)

    def test_round_rest_segment_uses_template_value(self) -> None:
        template = WorkoutTemplate(
            name="Custom rest",
            category=TrainingCategory.STRENGTH,
            training_type=TrainingType.CIRCUIT,
            purpose="Test",
            time_settings=WorkoutTimeSettings(
                work_seconds=1,
                rest_seconds=1,
                rounds=2,
                rest_between_rounds_seconds=17,
            ),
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
            time_settings=WorkoutTimeSettings(
                work_seconds=1,
                rest_seconds=1,
                rounds=1,
            ),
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

    def test_preparation_keeps_single_ten_second_countdown_sound(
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

        self.assertEqual(sound_cues_for_snapshot(snapshot), ())

    def test_preparation_final_seconds_keep_ten_second_countdown_running(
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

    def test_preparation_custom_final_countdown_does_not_repeat(self) -> None:
        snapshot = TimerSnapshot(
            phase=TimerPhase.PREPARE,
            title="Get ready",
            seconds_remaining=2,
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

    def test_resume_replays_current_preparation_countdown_sound(self) -> None:
        early_prepare = TimerSnapshot(
            phase=TimerPhase.PREPARE,
            title="Get ready",
            seconds_remaining=8,
            round_number=0,
            total_rounds=1,
            segment_index=0,
            total_segments=1,
            segment_duration_seconds=START_PREPARATION_SECONDS,
            next_title="Squat",
        )
        middle_prepare = TimerSnapshot(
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
        final_prepare = TimerSnapshot(
            phase=TimerPhase.PREPARE,
            title="Get ready",
            seconds_remaining=2,
            round_number=0,
            total_rounds=1,
            segment_index=0,
            total_segments=1,
            segment_duration_seconds=START_PREPARATION_SECONDS,
            next_title="Squat",
        )

        self.assertEqual(
            resume_sound_cues_for_snapshot(early_prepare),
            (SoundCue.PREPARATION_START,),
        )
        self.assertEqual(
            resume_sound_cues_for_snapshot(middle_prepare),
            (SoundCue.PREPARATION_START,),
        )
        self.assertEqual(
            resume_sound_cues_for_snapshot(final_prepare),
            (SoundCue.PREPARATION_START,),
        )

    def test_work_last_three_seconds_have_final_countdown_sound_cues(self) -> None:
        snapshot = TimerSnapshot(
            phase=TimerPhase.WORK,
            title="Squat",
            seconds_remaining=3,
            round_number=1,
            total_rounds=1,
            segment_index=2,
            total_segments=4,
            segment_duration_seconds=10,
            next_title="Rest",
        )

        self.assertIn(SoundCue.FINAL_COUNTDOWN, sound_cues_for_snapshot(snapshot))

    def test_work_custom_final_countdown_does_not_repeat(self) -> None:
        snapshot = TimerSnapshot(
            phase=TimerPhase.WORK,
            title="Squat",
            seconds_remaining=2,
            round_number=1,
            total_rounds=1,
            segment_index=2,
            total_segments=4,
            segment_duration_seconds=10,
            next_title="Rest",
        )

        self.assertEqual(sound_cues_for_snapshot(snapshot), ())

    def test_resume_replays_current_work_final_countdown_sound(self) -> None:
        snapshot = TimerSnapshot(
            phase=TimerPhase.WORK,
            title="Squat",
            seconds_remaining=2,
            round_number=1,
            total_rounds=1,
            segment_index=2,
            total_segments=4,
            segment_duration_seconds=10,
            next_title="Rest",
        )

        self.assertEqual(
            resume_sound_cues_for_snapshot(snapshot), (SoundCue.FINAL_COUNTDOWN,)
        )

    def test_work_to_rest_transition_has_exercise_complete_sound(self) -> None:
        previous_snapshot = TimerSnapshot(
            phase=TimerPhase.WORK,
            title="Squat",
            seconds_remaining=1,
            round_number=1,
            total_rounds=1,
            segment_index=1,
            total_segments=4,
            segment_duration_seconds=10,
            next_title="Rest",
        )
        current_snapshot = TimerSnapshot(
            phase=TimerPhase.REST,
            title="Rest",
            seconds_remaining=20,
            round_number=1,
            total_rounds=1,
            segment_index=2,
            total_segments=4,
            segment_duration_seconds=20,
            next_title="Push-up",
        )

        self.assertEqual(
            transition_sound_cues_for_snapshots(previous_snapshot, current_snapshot),
            (SoundCue.EXERCISE_COMPLETE,),
        )

    def test_work_to_short_rest_uses_rest_countdown_without_extra_complete_sound(
        self,
    ) -> None:
        previous_snapshot = TimerSnapshot(
            phase=TimerPhase.WORK,
            title="Squat",
            seconds_remaining=1,
            round_number=1,
            total_rounds=1,
            segment_index=1,
            total_segments=4,
            segment_duration_seconds=10,
            next_title="Rest",
        )
        current_snapshot = TimerSnapshot(
            phase=TimerPhase.REST,
            title="Rest",
            seconds_remaining=5,
            round_number=1,
            total_rounds=1,
            segment_index=2,
            total_segments=4,
            segment_duration_seconds=5,
            next_title="Push-up",
        )

        self.assertEqual(
            transition_sound_cues_for_snapshots(previous_snapshot, current_snapshot), ()
        )

    def test_rest_last_ten_seconds_have_rest_countdown_sound_cues(self) -> None:
        snapshot = TimerSnapshot(
            phase=TimerPhase.REST,
            title="Rest",
            seconds_remaining=10,
            round_number=1,
            total_rounds=1,
            segment_index=2,
            total_segments=4,
            segment_duration_seconds=20,
            next_title="Push-up",
        )

        self.assertEqual(sound_cues_for_snapshot(snapshot), (SoundCue.REST_COUNTDOWN,))

    def test_rest_custom_countdown_does_not_repeat(self) -> None:
        snapshot = TimerSnapshot(
            phase=TimerPhase.REST,
            title="Rest",
            seconds_remaining=9,
            round_number=1,
            total_rounds=1,
            segment_index=2,
            total_segments=4,
            segment_duration_seconds=20,
            next_title="Push-up",
        )

        self.assertEqual(sound_cues_for_snapshot(snapshot), ())

    def test_resume_replays_current_rest_countdown_sound(self) -> None:
        snapshot = TimerSnapshot(
            phase=TimerPhase.REST,
            title="Rest",
            seconds_remaining=9,
            round_number=1,
            total_rounds=1,
            segment_index=2,
            total_segments=4,
            segment_duration_seconds=20,
            next_title="Push-up",
        )

        self.assertEqual(
            resume_sound_cues_for_snapshot(snapshot), (SoundCue.REST_COUNTDOWN,)
        )

    def test_work_midpoint_has_sound_cue(self) -> None:
        snapshot = TimerSnapshot(
            phase=TimerPhase.WORK,
            title="Squat",
            seconds_remaining=15,
            round_number=1,
            total_rounds=1,
            segment_index=1,
            total_segments=4,
            segment_duration_seconds=30,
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
            time_settings=WorkoutTimeSettings(
                work_seconds=10,
                rest_seconds=5,
                rounds=2,
            ),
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
            seconds_remaining=15,
            round_number=1,
            total_rounds=3,
            segment_index=3,
            total_segments=10,
            segment_duration_seconds=20,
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
            (SoundCue.WORKOUT_COMPLETE,),
        )

    def test_preparation_start_has_sound_cue(self) -> None:
        snapshot = TimerSnapshot(
            phase=TimerPhase.PREPARE,
            title="Get ready",
            seconds_remaining=START_PREPARATION_SECONDS,
            round_number=0,
            total_rounds=0,
            segment_index=0,
            total_segments=4,
            segment_duration_seconds=START_PREPARATION_SECONDS,
            next_title="Squat",
        )

        self.assertEqual(
            sound_cues_for_snapshot(snapshot), (SoundCue.PREPARATION_START,)
        )

    def test_final_countdown_uses_solid_fallback_bell_pattern(self) -> None:
        self.assertEqual(bell_pattern_for_sound_cue(SoundCue.FINAL_COUNTDOWN), (0, 90))
        self.assertEqual(bell_pattern_for_sound_cue(SoundCue.REST_COUNTDOWN), (0, 120))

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

    def test_countdown_cues_use_selected_custom_sounds(self) -> None:
        expected_file_names = {
            SoundCue.PREPARATION_START: "ten_seconds_countdown_start.wav",
            SoundCue.FINAL_COUNTDOWN: "three_seconds_and_final_beep.mp3",
            SoundCue.REST_COUNTDOWN: "ten_seconds_countdown_start.wav",
            SoundCue.EXERCISE_COMPLETE: "three_seconds-beep.mp3",
            SoundCue.WORKOUT_COMPLETE: "soft_finish_chime.wav",
        }

        for cue, file_name in expected_file_names.items():
            with self.subTest(cue=cue):
                sound_path = custom_sound_path_for_sound_cue(cue)

                self.assertIsNotNone(sound_path)
                self.assertEqual(sound_path.name, file_name)
                self.assertIsNone(native_sound_name_for_sound_cue(cue))

    def test_last_three_seconds_and_exercise_complete_use_louder_volume(self) -> None:
        self.assertEqual(
            custom_sound_volume_for_sound_cue(SoundCue.FINAL_COUNTDOWN), "2.8"
        )
        self.assertEqual(
            custom_sound_volume_for_sound_cue(SoundCue.EXERCISE_COMPLETE), "2.4"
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

    def test_sound_event_settings_define_mode_and_enabled_state(self) -> None:
        settings = sound_event_settings_for_cue(SoundCue.WORK_MIDPOINT)

        self.assertTrue(settings.enabled)
        self.assertEqual(settings.mode, SoundMode.NATIVE_SOUND)
        self.assertTrue(sound_cue_enabled(SoundCue.WORK_MIDPOINT))
        self.assertIs(SOUND_EVENT_SETTINGS[SoundCue.WORK_MIDPOINT], settings)

    def test_configurable_sound_events_start_with_sound_choices(self) -> None:
        settings_with_sound_choices = [
            sound_event_settings_for_cue(cue)
            for cue, _title, _subtitle in SOUND_SETTING_EVENTS
        ]

        self.assertTrue(
            all(
                settings.native_sound_name is not None
                or settings.custom_sound_path is not None
                or settings.voice_message is not None
                for settings in settings_with_sound_choices
            )
        )

    def test_sound_event_settings_can_be_changed_globally(self) -> None:
        original_settings = sound_event_settings_for_cue(SoundCue.WORK_MIDPOINT)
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

        try:
            update_sound_enabled(SoundCue.WORK_MIDPOINT, False)

            self.assertFalse(sound_cue_enabled(SoundCue.WORK_MIDPOINT))
            self.assertNotIn(SoundCue.WORK_MIDPOINT, sound_cues_for_snapshot(snapshot))

            update_native_sound_for_cue(SoundCue.WORK_MIDPOINT, "Ping")

            self.assertTrue(sound_cue_enabled(SoundCue.WORK_MIDPOINT))
            self.assertEqual(
                native_sound_name_for_sound_cue(SoundCue.WORK_MIDPOINT), "Ping"
            )

            update_custom_sound_for_cue(
                SoundCue.WORK_MIDPOINT,
                "temp/sounds/selected/three_seconds-beep.mp3",
            )

            self.assertTrue(sound_cue_enabled(SoundCue.WORK_MIDPOINT))
            self.assertEqual(
                custom_sound_path_for_sound_cue(SoundCue.WORK_MIDPOINT).name,
                "three_seconds-beep.mp3",
            )
            self.assertIsNone(native_sound_name_for_sound_cue(SoundCue.WORK_MIDPOINT))
        finally:
            update_sound_event_settings(SoundCue.WORK_MIDPOINT, original_settings)

    def test_voice_sound_events_do_not_return_native_sound_names(self) -> None:
        self.assertIsNone(native_sound_name_for_sound_cue(SoundCue.ROUND_START))
        self.assertEqual(
            voice_message_for_sound_cue(SoundCue.ROUND_START), "Round started"
        )

    def test_voice_cues_to_prepare_are_defined_in_sound_settings(self) -> None:
        self.assertEqual(
            VOICE_CUES_TO_PREPARE,
            (
                SoundCue.FIRST_EXERCISE_START,
                SoundCue.ROUND_START,
                SoundCue.LAST_ROUND_START,
                SoundCue.LAST_EXERCISE_START,
            ),
        )

    def test_sound_timing_settings_collect_countdown_values(self) -> None:
        self.assertEqual(SOUND_TIMING.start_preparation_seconds, 10)
        self.assertEqual(SOUND_TIMING.preparation_countdown_seconds, 10)
        self.assertEqual(SOUND_TIMING.final_countdown_seconds, 3)
        self.assertEqual(SOUND_TIMING.rest_countdown_seconds, 10)
        self.assertTrue(SOUND_TIMING.work_midpoint_enabled)

    def test_completed_workout_uses_selected_final_sound(self) -> None:
        sound_path = custom_sound_path_for_sound_cue(SoundCue.WORKOUT_COMPLETE)

        self.assertIsNotNone(sound_path)
        self.assertEqual(sound_path.name, "soft_finish_chime.wav")

    def test_soft_fanfare_sequence_is_disabled_when_final_file_is_configured(
        self,
    ) -> None:
        self.assertEqual(
            native_sound_sequence_for_sound_cue(SoundCue.WORKOUT_FANFARE), ()
        )


if __name__ == "__main__":
    unittest.main()
