from __future__ import annotations

from typing import Any

import customtkinter as ctk

from rails_fitness_timer.templates import WorkoutTemplate
from rails_fitness_timer.timer import (
    ActiveTimer,
    TimerPhase,
    TimerSnapshot,
    format_clock,
)
from rails_fitness_timer.ui.theme import (
    COLOR_MUTED,
    COLOR_PRIMARY,
    COLOR_SURFACE_RAISED,
    COLOR_TEXT,
    PHASE_COLORS,
)


def render_active_timer(app: Any, template: WorkoutTemplate) -> None:
    app.active_timer = ActiveTimer(template)
    app.timer_running = True
    app.timer_summary_scheduled = False

    screen = app.make_screen()
    container = ctk.CTkFrame(screen, fg_color="transparent")
    container.pack(fill="both", expand=True, padx=20, pady=18)
    app._render_top_bar(container, back_command=lambda: app.show_details(template))

    phase_label = ctk.CTkLabel(
        container,
        text="",
        text_color=COLOR_PRIMARY,
        font=ctk.CTkFont(size=34, weight="bold"),
    )
    phase_label.pack(pady=(64, 10))

    title_label = ctk.CTkLabel(
        container,
        text="",
        text_color=COLOR_TEXT,
        font=ctk.CTkFont(size=28, weight="bold"),
        wraplength=320,
    )
    title_label.pack()

    time_label = ctk.CTkLabel(
        container,
        text="00:00",
        text_color=COLOR_TEXT,
        font=ctk.CTkFont(size=78, weight="bold"),
    )
    time_label.pack(pady=(26, 14))

    round_label = ctk.CTkLabel(
        container,
        text_color=COLOR_MUTED,
        font=ctk.CTkFont(size=13, weight="bold"),
        wraplength=320,
    )
    round_label.pack()

    next_label = ctk.CTkLabel(
        container,
        text_color=COLOR_MUTED,
        font=ctk.CTkFont(size=13),
        wraplength=320,
    )
    next_label.pack(pady=(8, 24))

    progress_bar = ctk.CTkProgressBar(
        container,
        height=10,
        corner_radius=999,
        fg_color=COLOR_SURFACE_RAISED,
        progress_color=COLOR_PRIMARY,
    )
    progress_bar.pack(fill="x", pady=(0, 24))

    pause_button = ctk.CTkButton(
        container,
        text="Pause",
        height=54,
        corner_radius=16,
        fg_color=COLOR_PRIMARY,
        hover_color="#65E6A4",
        text_color="#08130D",
        font=ctk.CTkFont(size=15, weight="bold"),
    )
    pause_button.pack(fill="x", pady=(0, 10))

    secondary_actions = ctk.CTkFrame(container, fg_color="transparent")
    secondary_actions.pack(fill="x")
    secondary_actions.grid_columnconfigure((0, 1, 2), weight=1, uniform="timer")
    app._timer_action_button(secondary_actions, "Skip", app._skip_timer_segment, 0)
    app._timer_action_button(secondary_actions, "Reset", app._reset_active_timer, 1)
    app._timer_action_button(
        secondary_actions,
        "Finish",
        lambda: (
            app._cancel_timer_tick(),
            app._stop_active_sounds(),
            app.show_workout_results(template, finished_early=True),
        ),
        2,
    )

    def render() -> None:
        if app.active_timer is None:
            return

        snapshot = app.active_timer.snapshot()
        if snapshot.is_complete:
            app.timer_running = False
            if not app.timer_summary_scheduled:
                app.timer_summary_scheduled = True
                app.show_workout_results(template)
            return

        accent = PHASE_COLORS[snapshot.phase]
        phase_label.configure(text=snapshot.phase.value.upper(), text_color=accent)
        title_label.configure(text=_title_text(snapshot))
        time_label.configure(text=format_clock(snapshot.seconds_remaining))
        section_prefix = f"{snapshot.section_name} · " if snapshot.section_name else ""
        round_label.configure(
            text=(
                f"{section_prefix}Round {snapshot.round_number} of {snapshot.total_rounds}"
                if snapshot.round_number
                else template.name
            )
        )
        next_label.configure(
            text=f"Next: {snapshot.next_title}" if snapshot.next_title else "Done"
        )
        progress_bar.configure(progress_color=accent)
        progress_bar.set(snapshot.progress)
        pause_button.configure(text="Pause" if app.timer_running else "Resume")

    def toggle_running() -> None:
        if app.active_timer is None:
            return
        if app.active_timer.is_complete:
            app.show_workout_results(template)
            return
        app.timer_running = not app.timer_running
        if not app.timer_running:
            app._cancel_timer_tick()
            app._stop_active_sounds()
        pause_button.configure(text="Pause" if app.timer_running else "Resume")
        if app.timer_running:
            app._play_resume_sound_cues()
            app._schedule_timer_tick(render)

    pause_button.configure(command=toggle_running)
    app.timer_render_callback = render
    render()
    app._play_sound_cues(app.active_timer.snapshot())
    app._schedule_timer_tick(render)


def _title_text(snapshot: TimerSnapshot) -> str:
    if snapshot.phase in {
        TimerPhase.REST,
        TimerPhase.ROUND_REST,
        TimerPhase.SECTION_REST,
    } and snapshot.title.lower().startswith("rest"):
        return ""

    return snapshot.title
