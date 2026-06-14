from __future__ import annotations

from typing import Any

import customtkinter as ctk

from rails_fitness_timer.templates import WorkoutTemplate, format_duration
from rails_fitness_timer.timer import active_duration_seconds
from rails_fitness_timer.ui.theme import (
    COLOR_BORDER,
    COLOR_MUTED,
    COLOR_PRIMARY,
    COLOR_QUIET,
    COLOR_SURFACE,
    COLOR_TEXT,
)


def render_workout_results(
    app: Any, template: WorkoutTemplate, finished_early: bool = False
) -> None:
    app.timer_running = False
    screen = app.make_screen()
    container = ctk.CTkFrame(screen, fg_color="transparent")
    container.pack(fill="both", expand=True, padx=20, pady=18)

    ctk.CTkLabel(
        container,
        text="Workout results",
        text_color=COLOR_TEXT,
        font=ctk.CTkFont(size=32, weight="bold"),
        anchor="w",
    ).pack(fill="x", pady=(34, 6))
    ctk.CTkLabel(
        container,
        text=template.name,
        text_color=COLOR_PRIMARY,
        font=ctk.CTkFont(size=18, weight="bold"),
        anchor="w",
        wraplength=330,
    ).pack(fill="x")
    ctk.CTkLabel(
        container,
        text="Finished early" if finished_early else "Completed workout",
        text_color=COLOR_MUTED,
        font=ctk.CTkFont(size=13),
        anchor="w",
    ).pack(fill="x", pady=(6, 22))

    results = ctk.CTkFrame(container, fg_color="transparent")
    results.pack(fill="x")
    results.grid_columnconfigure((0, 1), weight=1, uniform="result")

    result_metrics = (
        ("Duration", format_duration(active_duration_seconds(template))),
        ("Exercises", str(template.exercise_count)),
        ("Rounds", str(template.rounds)),
        ("Type", template.training_type.value),
    )
    for index, (label, value) in enumerate(result_metrics):
        metric = ctk.CTkFrame(
            results,
            fg_color=COLOR_SURFACE,
            corner_radius=16,
            border_width=1,
            border_color=COLOR_BORDER,
        )
        metric.grid(row=index // 2, column=index % 2, sticky="ew", padx=5, pady=5)
        ctk.CTkLabel(
            metric,
            text=label,
            text_color=COLOR_QUIET,
            font=ctk.CTkFont(size=11, weight="bold"),
        ).pack(anchor="w", padx=13, pady=(12, 0))
        ctk.CTkLabel(
            metric,
            text=value,
            text_color=COLOR_TEXT,
            font=ctk.CTkFont(size=16, weight="bold"),
            wraplength=130,
        ).pack(anchor="w", padx=13, pady=(3, 12))

    ctk.CTkButton(
        container,
        text="Back to templates",
        height=56,
        corner_radius=16,
        fg_color=COLOR_PRIMARY,
        hover_color="#65E6A4",
        text_color="#08130D",
        font=ctk.CTkFont(size=15, weight="bold"),
        command=app.show_templates,
    ).pack(fill="x", pady=(28, 0))
