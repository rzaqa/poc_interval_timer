from __future__ import annotations

import subprocess
import sys
import tempfile
from dataclasses import replace
from pathlib import Path
from tkinter import TclError
from typing import Callable, Literal

import customtkinter as ctk

from rails_fitness_timer.sound_settings import VOICE_CUES_TO_PREPARE, SoundCue
from rails_fitness_timer.templates import (
    DEFAULT_TEMPLATES,
    Exercise,
    TrainingCategory,
    TrainingType,
    WorkoutSection,
    WorkoutTemplate,
    format_duration,
)
from rails_fitness_timer.timer import (
    ActiveTimer,
    TimerSnapshot,
    active_duration_seconds,
    bell_pattern_for_sound_cue,
    custom_sound_path_for_sound_cue,
    custom_sound_volume_for_sound_cue,
    native_sound_name_for_sound_cue,
    native_sound_sequence_for_sound_cue,
    resume_sound_cues_for_snapshot,
    sound_cues_for_snapshot,
    transition_sound_cues_for_snapshots,
    voice_message_for_sound_cue,
)
from rails_fitness_timer.ui.screens.active_timer import render_active_timer
from rails_fitness_timer.ui.screens.sound_settings import render_sound_settings
from rails_fitness_timer.ui.screens.workout_results import render_workout_results
from rails_fitness_timer.ui.theme import (
    COLOR_BACKGROUND,
    COLOR_BORDER,
    COLOR_DANGER,
    COLOR_MUTED,
    COLOR_PRIMARY,
    COLOR_QUIET,
    COLOR_SURFACE,
    COLOR_SURFACE_RAISED,
    COLOR_SURFACE_REST,
    COLOR_TEXT,
    NATIVE_SOUND_VOLUME,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
)


class RailFitnessTimerApp(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("green")

        self.title("Rail's Fitness Timer")
        self.geometry(f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}")
        self.minsize(WINDOW_WIDTH, WINDOW_HEIGHT)
        self.maxsize(WINDOW_WIDTH, WINDOW_HEIGHT)
        self.configure(fg_color=COLOR_BACKGROUND)

        self.default_templates = list(DEFAULT_TEMPLATES)
        self.created_templates: list[WorkoutTemplate] = []
        self.selected_category: TrainingCategory | None = None
        self.active_template = self.default_templates[0]
        self.active_timer: ActiveTimer | None = None
        self.timer_running = False
        self.timer_after_id: str | None = None
        self.timer_render_callback: Callable[[], None] | None = None
        self.timer_summary_scheduled = False
        self.played_sound_cues: set[tuple[int, int, str]] = set()
        self.sound_processes: list[subprocess.Popen[bytes]] = []
        self.sound_after_ids: list[str] = []
        self.voice_message_paths: dict[str, Path] = {}
        self._active_scroll_canvas = None
        self._active_scroll_axis: Literal["x", "y"] = "y"
        self.bind_all("<MouseWheel>", self._scroll_active_area, add="+")
        self.bind_all("<Button-4>", self._scroll_active_area, add="+")
        self.bind_all("<Button-5>", self._scroll_active_area, add="+")
        self._prepare_voice_messages()

        self.show_templates()

    def clear_screen(self) -> None:
        self._active_scroll_canvas = None
        self._cancel_timer_tick()
        self.timer_render_callback = None
        self.timer_summary_scheduled = False
        self.played_sound_cues.clear()
        for widget in self.winfo_children():
            widget.destroy()

    def make_screen(self) -> ctk.CTkFrame:
        self.clear_screen()
        screen = ctk.CTkFrame(self, fg_color=COLOR_BACKGROUND, corner_radius=0)
        screen.pack(fill="both", expand=True)
        return screen

    def _connect_scrollable_area(
        self,
        scrollable_frame: ctk.CTkScrollableFrame,
        axis: Literal["x", "y"] = "y",
    ) -> None:
        canvas = scrollable_frame._parent_canvas
        parent_frame = scrollable_frame._parent_frame

        def activate_scroll_area(_event: object) -> None:
            self._active_scroll_canvas = canvas
            self._active_scroll_axis = axis

        for widget in (scrollable_frame, canvas, parent_frame):
            widget.bind("<Enter>", activate_scroll_area, add="+")

    def _scroll_active_area(self, event: object) -> None:
        canvas = self._active_scroll_canvas
        if canvas is None or not canvas.winfo_exists():
            return

        amount = self._scroll_amount(event)
        if amount == 0:
            return

        if self._active_scroll_axis == "x":
            canvas.xview_scroll(amount, "units")
        else:
            canvas.yview_scroll(amount, "units")

    @staticmethod
    def _scroll_amount(event: object) -> int:
        button_number = getattr(event, "num", None)
        if button_number == 4:
            return -3
        if button_number == 5:
            return 3

        delta = getattr(event, "delta", 0)
        if sys.platform == "darwin":
            amount = -int(delta)
        elif sys.platform.startswith("win"):
            amount = -int(delta / 120)
        else:
            amount = -int(delta)

        if amount == 0 and delta:
            return -1 if delta > 0 else 1
        return amount

    def _save_template(
        self,
        original_template: WorkoutTemplate,
        edited_template: WorkoutTemplate,
        is_duplicate: bool,
    ) -> None:
        if is_duplicate or self._is_default_template(original_template):
            self.created_templates.append(edited_template)
            self.show_details(edited_template)
            return

        replaced_existing_template = any(
            template is original_template for template in self.created_templates
        )
        self.created_templates = [
            edited_template if template is original_template else template
            for template in self.created_templates
        ]
        if not replaced_existing_template:
            self.created_templates.append(edited_template)
        self.show_details(edited_template)

    def _is_default_template(self, template: WorkoutTemplate) -> bool:
        return any(
            default_template is template for default_template in self.default_templates
        )

    def show_templates(self) -> None:
        screen = self.make_screen()
        container = ctk.CTkFrame(screen, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=20, pady=18)

        header = ctk.CTkFrame(container, fg_color="transparent")
        header.pack(fill="x", pady=(6, 18))

        title_area = ctk.CTkFrame(header, fg_color="transparent")
        title_area.pack(side="left", fill="x", expand=True)

        ctk.CTkLabel(
            title_area,
            text="RFT",
            justify="left",
            text_color=COLOR_TEXT,
            font=ctk.CTkFont(size=44, weight="bold"),
        ).pack(anchor="w")
        ctk.CTkLabel(
            title_area,
            text="Rail's Fitness Timer",
            text_color=COLOR_MUTED,
            font=ctk.CTkFont(size=15, weight="bold"),
        ).pack(anchor="w", pady=(4, 0))
        ctk.CTkLabel(
            title_area,
            text="Choose a template and start training.",
            text_color=COLOR_MUTED,
            font=ctk.CTkFont(size=13),
        ).pack(anchor="w", pady=(6, 0))

        header_actions = ctk.CTkFrame(header, fg_color="transparent")
        header_actions.pack(side="right", padx=(12, 0))

        ctk.CTkButton(
            header_actions,
            text="⚙",
            width=46,
            height=46,
            fg_color=COLOR_SURFACE,
            hover_color=COLOR_SURFACE_RAISED,
            border_width=1,
            border_color=COLOR_BORDER,
            text_color=COLOR_TEXT,
            font=ctk.CTkFont(size=22, weight="bold"),
            command=self.show_sound_settings,
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            header_actions,
            text="+",
            width=46,
            height=46,
            fg_color=COLOR_SURFACE,
            hover_color=COLOR_SURFACE_RAISED,
            border_width=1,
            border_color=COLOR_BORDER,
            text_color=COLOR_TEXT,
            font=ctk.CTkFont(size=24, weight="bold"),
            command=lambda: self.show_editor(
                self.default_templates[0], is_duplicate=True
            ),
        ).pack(side="left")

        self._render_category_filters(container)
        self._render_template_list(container)

    def _render_category_filters(self, parent: ctk.CTkFrame) -> None:
        filters = ctk.CTkFrame(
            parent,
            fg_color="transparent",
        )
        filters.pack(fill="x", pady=(0, 12))
        filters.grid_columnconfigure((0, 1, 2), weight=1, uniform="category")

        filter_options: tuple[tuple[str, TrainingCategory | None], ...] = (
            ("All", None),
            *((category.value, category) for category in TrainingCategory),
        )
        for index, (label, category) in enumerate(filter_options):
            self._category_button(filters, label, category, index // 3, index % 3)

    def _category_button(
        self,
        parent: ctk.CTkFrame,
        label: str,
        category: TrainingCategory | None,
        row: int,
        column: int,
    ) -> None:
        is_active = self.selected_category == category
        ctk.CTkButton(
            parent,
            text=label,
            height=34,
            corner_radius=17,
            fg_color=COLOR_PRIMARY if is_active else COLOR_SURFACE,
            hover_color=COLOR_PRIMARY if is_active else COLOR_SURFACE_RAISED,
            border_width=1,
            border_color=COLOR_PRIMARY if is_active else COLOR_BORDER,
            text_color="#08130D" if is_active else COLOR_MUTED,
            font=ctk.CTkFont(size=12, weight="bold"),
            command=lambda: self._select_category(category),
        ).grid(row=row, column=column, sticky="ew", padx=3, pady=4)

    def _select_category(self, category: TrainingCategory | None) -> None:
        self.selected_category = category
        self.show_templates()

    def _render_template_list(self, parent: ctk.CTkFrame) -> None:
        list_frame = ctk.CTkScrollableFrame(
            parent,
            fg_color="transparent",
            scrollbar_button_color=COLOR_SURFACE_RAISED,
            scrollbar_button_hover_color=COLOR_PRIMARY,
        )
        list_frame.pack(fill="both", expand=True)
        self._connect_scrollable_area(list_frame)

        default_templates = self._filter_templates(self.default_templates)
        created_templates = self._filter_templates(self.created_templates)

        self._template_section(list_frame, "Default templates", default_templates)
        self._template_section(
            list_frame,
            "Created templates",
            created_templates,
            empty_message="No created templates yet.",
        )

    def _filter_templates(
        self, templates: list[WorkoutTemplate]
    ) -> list[WorkoutTemplate]:
        return [
            template
            for template in templates
            if self.selected_category is None
            or template.category == self.selected_category
        ]

    def _template_section(
        self,
        parent: ctk.CTkScrollableFrame,
        title: str,
        templates: list[WorkoutTemplate],
        empty_message: str | None = None,
    ) -> None:
        ctk.CTkLabel(
            parent,
            text=title,
            text_color=COLOR_TEXT,
            font=ctk.CTkFont(size=16, weight="bold"),
            anchor="w",
        ).pack(fill="x", pady=(4, 10))

        if not templates and empty_message is not None:
            ctk.CTkLabel(
                parent,
                text=empty_message,
                text_color=COLOR_QUIET,
                fg_color=COLOR_SURFACE,
                corner_radius=16,
                font=ctk.CTkFont(size=13),
                anchor="center",
            ).pack(fill="x", pady=(0, 16), ipady=18)
            return

        for template in templates:
            self._template_card(parent, template)

    def _template_card(
        self, parent: ctk.CTkScrollableFrame, template: WorkoutTemplate
    ) -> None:
        card = ctk.CTkFrame(
            parent,
            fg_color=COLOR_SURFACE,
            corner_radius=18,
            border_width=1,
            border_color=COLOR_BORDER,
        )
        card.pack(fill="x", pady=(0, 12))

        header = ctk.CTkFrame(card, fg_color="transparent")
        header.pack(fill="x", padx=16, pady=(16, 8))

        text_area = ctk.CTkFrame(header, fg_color="transparent")
        text_area.pack(side="left", fill="x", expand=True)

        ctk.CTkLabel(
            text_area,
            text=template.name,
            text_color=COLOR_TEXT,
            font=ctk.CTkFont(size=17, weight="bold"),
            anchor="w",
        ).pack(anchor="w")
        ctk.CTkLabel(
            text_area,
            text=f"{template.category.value} · {template.training_type.value}",
            text_color=COLOR_MUTED,
            font=ctk.CTkFont(size=12),
            anchor="w",
        ).pack(anchor="w", pady=(3, 0))

        self._pill_label(
            header,
            template.category.value,
            text_color=COLOR_PRIMARY,
            fg_color="#163826",
        ).pack(side="right", anchor="n", padx=(10, 0))

        ctk.CTkLabel(
            card,
            text=template.purpose,
            text_color=COLOR_MUTED,
            font=ctk.CTkFont(size=12),
            justify="left",
            wraplength=300,
            anchor="w",
        ).pack(fill="x", padx=16, pady=(0, 10))

        chips = ctk.CTkFrame(card, fg_color="transparent")
        chips.pack(fill="x", padx=16, pady=(0, 16))

        for value in (
            *template.key_parameters,
            format_duration(active_duration_seconds(template)),
        ):
            self._pill_label(
                chips,
                value,
                text_color=COLOR_MUTED,
                fg_color=COLOR_SURFACE_RAISED,
            ).pack(side="left", padx=(0, 6), pady=(2, 0))

        self._bind_click_tree(card, lambda: self.show_details(template))

    def _pill_label(
        self,
        parent: ctk.CTkFrame,
        text: str,
        text_color: str,
        fg_color: str,
    ) -> ctk.CTkFrame:
        pill = ctk.CTkFrame(parent, fg_color=fg_color, corner_radius=12)
        ctk.CTkLabel(
            pill,
            text=text,
            text_color=text_color,
            font=ctk.CTkFont(size=11, weight="bold"),
        ).pack(padx=8, pady=5)
        return pill

    def _bind_click_tree(
        self, widget: ctk.CTkBaseClass, command: Callable[[], None]
    ) -> None:
        widget.bind("<Button-1>", lambda _event: command(), add="+")
        for child in widget.winfo_children():
            self._bind_click_tree(child, command)

    def show_details(self, template: WorkoutTemplate) -> None:
        self.active_template = template
        screen = self.make_screen()
        container = ctk.CTkScrollableFrame(
            screen,
            fg_color="transparent",
            scrollbar_button_color=COLOR_SURFACE_RAISED,
        )
        container.pack(fill="both", expand=True, padx=20, pady=18)
        self._connect_scrollable_area(container)

        self._render_top_bar(
            container,
            back_command=self.show_templates,
            actions=(
                ("Edit", lambda: self.show_editor(template)),
                ("Duplicate", lambda: self.show_editor(template, is_duplicate=True)),
            ),
        )

        ctk.CTkLabel(
            container,
            text="Workout details",
            text_color=COLOR_MUTED,
            font=ctk.CTkFont(size=13, weight="bold"),
            anchor="w",
        ).pack(fill="x", pady=(2, 0))
        ctk.CTkLabel(
            container,
            text=template.name,
            text_color=COLOR_TEXT,
            font=ctk.CTkFont(size=30, weight="bold"),
            anchor="w",
        ).pack(fill="x", pady=(8, 4))
        ctk.CTkLabel(
            container,
            text=f"{template.category.value} · {template.training_type.value}",
            text_color=COLOR_PRIMARY,
            font=ctk.CTkFont(size=13, weight="bold"),
            anchor="w",
        ).pack(fill="x")
        ctk.CTkLabel(
            container,
            text=template.purpose,
            text_color=COLOR_MUTED,
            font=ctk.CTkFont(size=13),
            justify="left",
            wraplength=330,
            anchor="w",
        ).pack(fill="x", pady=(8, 16))

        self._metric_grid(container, template)

        ctk.CTkButton(
            container,
            text="Start workout",
            height=68,
            corner_radius=18,
            fg_color=COLOR_PRIMARY,
            hover_color="#65E6A4",
            text_color="#08130D",
            font=ctk.CTkFont(size=18, weight="bold"),
            command=lambda: self.show_active_timer(template),
        ).pack(fill="x", pady=(22, 12))

        self._exercise_list(container, template)

    def _render_top_bar(
        self,
        parent: ctk.CTkFrame,
        back_command: Callable[[], None],
        actions: tuple[tuple[str, Callable[[], None]], ...] = (),
    ) -> None:
        top = ctk.CTkFrame(parent, fg_color="transparent")
        top.pack(fill="x", pady=(6, 16))

        ctk.CTkButton(
            top,
            text="‹",
            width=46,
            height=44,
            fg_color=COLOR_SURFACE,
            hover_color=COLOR_SURFACE_RAISED,
            border_width=1,
            border_color=COLOR_BORDER,
            text_color=COLOR_TEXT,
            font=ctk.CTkFont(size=28, weight="bold"),
            command=back_command,
        ).pack(side="left")

        for text, command in reversed(actions):
            ctk.CTkButton(
                top,
                text=text,
                width=92 if len(text) > 4 else 64,
                height=44,
                fg_color=COLOR_SURFACE,
                hover_color=COLOR_SURFACE_RAISED,
                border_width=1,
                border_color=COLOR_BORDER,
                text_color=COLOR_TEXT,
                font=ctk.CTkFont(size=13, weight="bold"),
                command=command,
            ).pack(side="right", padx=(8, 0))

    def _metric_grid(self, parent: ctk.CTkFrame, template: WorkoutTemplate) -> None:
        grid = ctk.CTkFrame(parent, fg_color="transparent")
        grid.pack(fill="x")
        grid.grid_columnconfigure((0, 1), weight=1, uniform="metric")

        metrics = (
            (
                "Work",
                f"{template.work_seconds} sec" if template.work_seconds else "By task",
            ),
            (
                "Sections" if template.sections else "Rest",
                (
                    f"{template.section_count} {template.section_label.lower()}s"
                    if template.sections
                    else f"{template.rest_seconds or template.transition_seconds} sec"
                    if template.rest_seconds or template.transition_seconds
                    else "Remaining"
                ),
            ),
            (
                "Rounds",
                str(max((section.rounds for section in template.sections), default=0))
                if template.sections
                else str(template.rounds),
            ),
            ("Duration", format_duration(active_duration_seconds(template))),
        )

        for index, (label, value) in enumerate(metrics):
            metric = ctk.CTkFrame(
                grid,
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
                font=ctk.CTkFont(size=17, weight="bold"),
            ).pack(anchor="w", padx=13, pady=(3, 12))

    def _duration_summary_detail(self, template: WorkoutTemplate) -> str:
        if template.sections:
            section_label = template.section_label.lower()
            section_label = (
                section_label if template.section_count == 1 else f"{section_label}s"
            )
            return (
                f"{template.section_count} {section_label} · "
                f"{template.exercise_count} exercises"
            )

        return (
            f"{template.exercise_count} exercises · "
            f"{template.rounds} rounds · "
            f"{template.work_seconds}s work / "
            f"{template.rest_seconds or template.transition_seconds}s rest"
        )

    def _exercise_list(self, parent: ctk.CTkFrame, template: WorkoutTemplate) -> None:
        if template.sections:
            self._section_list(parent, template)
            return

        ctk.CTkLabel(
            parent,
            text="Exercises",
            text_color=COLOR_TEXT,
            font=ctk.CTkFont(size=16, weight="bold"),
            anchor="w",
        ).pack(fill="x", pady=(18, 8))

        list_height = min(190, max(88, template.exercise_count * 44 + 18))
        list_frame = ctk.CTkScrollableFrame(
            parent,
            height=list_height,
            fg_color=COLOR_SURFACE,
            corner_radius=18,
            border_width=1,
            border_color=COLOR_BORDER,
            scrollbar_button_color=COLOR_SURFACE_RAISED,
        )
        list_frame.pack(fill="x")
        self._connect_scrollable_area(list_frame)

        for exercise in template.exercises:
            row = ctk.CTkFrame(list_frame, fg_color="transparent")
            row.pack(fill="x", padx=4, pady=2)
            detail = (
                f"{exercise.reps} reps"
                if exercise.reps
                else f"{template.work_seconds or template.interval_seconds or 0} sec"
            )
            ctk.CTkLabel(
                row,
                text=exercise.name,
                text_color=COLOR_TEXT,
                font=ctk.CTkFont(size=14),
                anchor="w",
            ).pack(side="left", fill="x", expand=True, padx=8, pady=8)
            ctk.CTkLabel(
                row,
                text=detail,
                text_color=COLOR_MUTED,
                font=ctk.CTkFont(size=12, weight="bold"),
            ).pack(side="right", padx=8)

    def _section_list(self, parent: ctk.CTkFrame, template: WorkoutTemplate) -> None:
        section_label = template.section_label
        ctk.CTkLabel(
            parent,
            text=f"{section_label}s",
            text_color=COLOR_TEXT,
            font=ctk.CTkFont(size=16, weight="bold"),
            anchor="w",
        ).pack(fill="x", pady=(18, 8))

        list_height = min(300, max(130, template.section_count * 112))
        list_frame = ctk.CTkScrollableFrame(
            parent,
            height=list_height,
            fg_color=COLOR_SURFACE,
            corner_radius=18,
            border_width=1,
            border_color=COLOR_BORDER,
            scrollbar_button_color=COLOR_SURFACE_RAISED,
        )
        list_frame.pack(fill="x")
        self._connect_scrollable_area(list_frame)

        for section in template.sections:
            section_frame = ctk.CTkFrame(list_frame, fg_color="transparent")
            section_frame.pack(fill="x", padx=6, pady=7)
            ctk.CTkLabel(
                section_frame,
                text=section.name,
                text_color=COLOR_TEXT,
                font=ctk.CTkFont(size=15, weight="bold"),
                anchor="w",
            ).pack(fill="x", padx=8, pady=(4, 2))
            ctk.CTkLabel(
                section_frame,
                text=(
                    f"{section.exercise_count} exercises · {section.rounds} rounds · "
                    f"{section.rest_between_exercises_seconds}s exercise rest · "
                    f"{section.rest_between_rounds_seconds}s round rest · "
                    f"{section.rest_after_section_seconds}s {section_label.lower()} rest"
                ),
                text_color=COLOR_MUTED,
                font=ctk.CTkFont(size=11),
                anchor="w",
                wraplength=320,
            ).pack(fill="x", padx=8, pady=(0, 4))

            for exercise in section.exercises:
                ctk.CTkLabel(
                    section_frame,
                    text=f"• {exercise.name}",
                    text_color=COLOR_TEXT,
                    font=ctk.CTkFont(size=13),
                    anchor="w",
                ).pack(fill="x", padx=14, pady=1)

    def _small_action(
        self, parent: ctk.CTkFrame, text: str, command: Callable[[], None]
    ) -> None:
        ctk.CTkButton(
            parent,
            text=text,
            height=44,
            fg_color=COLOR_SURFACE,
            hover_color=COLOR_SURFACE_RAISED,
            border_width=1,
            border_color=COLOR_BORDER,
            text_color=COLOR_TEXT,
            font=ctk.CTkFont(size=12, weight="bold"),
            command=command,
        ).pack(side="left", expand=True, fill="x", padx=4)

    def show_editor(
        self, template: WorkoutTemplate, is_duplicate: bool = False
    ) -> None:
        is_default_template = self._is_default_template(template)
        editor_title = (
            "Create template"
            if is_duplicate or is_default_template
            else "Edit template"
        )
        save_label = (
            "Save created template"
            if is_duplicate or is_default_template
            else "Save template"
        )
        editing_template = replace(
            template,
            name=(
                f"{template.name} Copy"
                if is_duplicate
                else f"{template.name} Custom"
                if is_default_template
                else template.name
            ),
        )
        category_var = ctk.StringVar(value=editing_template.category.value)
        training_type_var = ctk.StringVar(value=editing_template.training_type.value)
        work_var = ctk.IntVar(value=editing_template.work_seconds)
        rest_var = ctk.IntVar(
            value=editing_template.rest_seconds or editing_template.transition_seconds
        )
        rounds_var = ctk.IntVar(value=editing_template.rounds)
        round_rest_var = ctk.IntVar(value=editing_template.rest_between_rounds_seconds)
        stepper_normalizers: list[Callable[[], None]] = []
        exercise_items = list(editing_template.exercises)
        exercise_names = [exercise.name for exercise in exercise_items]
        exercise_entries: list[ctk.CTkEntry] = []
        uses_sections = bool(
            editing_template.sections
        ) or editing_template.training_type in {
            TrainingType.CIRCUIT,
            TrainingType.HIIT,
        }
        initial_sections = editing_template.sections
        if uses_sections and not initial_sections:
            initial_sections = (
                WorkoutSection(
                    name=f"{editing_template.section_label} 1",
                    exercises=editing_template.exercises or (Exercise("New exercise"),),
                    rounds=editing_template.rounds,
                    rest_between_exercises_seconds=rest_var.get(),
                    rest_between_rounds_seconds=round_rest_var.get(),
                    rest_after_section_seconds=60,
                ),
            )
        section_states: list[dict[str, object]] = [
            {
                "name": section.name,
                "work_seconds": next(
                    (
                        exercise.duration_seconds
                        for exercise in section.exercises
                        if exercise.duration_seconds is not None
                    ),
                    editing_template.work_seconds,
                ),
                "rounds": section.rounds,
                "rest_between_exercises_seconds": section.rest_between_exercises_seconds,
                "rest_between_rounds_seconds": section.rest_between_rounds_seconds,
                "rest_after_section_seconds": section.rest_after_section_seconds,
                "exercises": [exercise.name for exercise in section.exercises],
            }
            for section in initial_sections
        ]
        section_name_entries: list[ctk.CTkEntry] = []
        section_exercise_entries: list[list[ctk.CTkEntry]] = []

        def sync_exercise_names() -> None:
            for index, exercise_entry in enumerate(exercise_entries):
                if index < len(exercise_names) and self._widget_exists(exercise_entry):
                    exercise_names[index] = exercise_entry.get()

        def sync_section_state() -> None:
            for section_index, section_entry in enumerate(section_name_entries):
                if section_index >= len(section_states):
                    continue
                if self._widget_exists(section_entry):
                    section_states[section_index]["name"] = section_entry.get()

            for section_index, exercise_entry_group in enumerate(
                section_exercise_entries
            ):
                if section_index >= len(section_states):
                    continue
                exercise_names_for_section = section_states[section_index]["exercises"]
                if not isinstance(exercise_names_for_section, list):
                    continue
                for exercise_index, exercise_entry in enumerate(exercise_entry_group):
                    if exercise_index >= len(exercise_names_for_section):
                        continue
                    if self._widget_exists(exercise_entry):
                        exercise_names_for_section[exercise_index] = (
                            exercise_entry.get()
                        )

        def build_section_templates() -> tuple[WorkoutSection, ...]:
            sync_section_state()
            sections: list[WorkoutSection] = []
            for index, section_state in enumerate(section_states, start=1):
                raw_exercises = section_state["exercises"]
                exercise_names_for_section = (
                    raw_exercises if isinstance(raw_exercises, list) else []
                )
                section_exercises = tuple(
                    Exercise(str(exercise_name).strip() or "New exercise")
                    for exercise_name in exercise_names_for_section
                )
                if not section_exercises:
                    section_exercises = (Exercise("New exercise"),)

                section_work_seconds = max(int(section_state["work_seconds"]), 0)
                sections.append(
                    WorkoutSection(
                        name=str(section_state["name"]).strip()
                        or f"{editing_template.section_label} {index}",
                        exercises=tuple(
                            replace(exercise, duration_seconds=section_work_seconds)
                            for exercise in section_exercises
                        ),
                        rounds=max(int(section_state["rounds"]), 1),
                        rest_between_exercises_seconds=max(
                            int(section_state["rest_between_exercises_seconds"]), 0
                        ),
                        rest_between_rounds_seconds=max(
                            int(section_state["rest_between_rounds_seconds"]), 0
                        ),
                        rest_after_section_seconds=max(
                            int(section_state["rest_after_section_seconds"]), 0
                        ),
                    )
                )
            return tuple(sections)

        def build_edited_template() -> WorkoutTemplate:
            selected_category = TrainingCategory(category_var.get())
            selected_training_type = TrainingType(training_type_var.get())
            edited_sections = build_section_templates() if uses_sections else ()
            if edited_sections:
                edited_exercises = tuple(
                    exercise
                    for section in edited_sections
                    for exercise in section.exercises
                )
            else:
                sync_exercise_names()
                edited_exercises = tuple(
                    replace(
                        exercise,
                        name=exercise_names[index].strip() or exercise.name,
                    )
                    for index, exercise in enumerate(exercise_items)
                )
            rest_seconds = (
                rest_var.get()
                if editing_template.rest_seconds
                or selected_training_type
                in {
                    TrainingType.HIIT,
                    TrainingType.TABATA,
                    TrainingType.BOXING,
                }
                else 0
            )
            transition_seconds = 0 if rest_seconds else rest_var.get()
            edited_time_settings = replace(
                editing_template.time_settings,
                work_seconds=(
                    max(int(section_states[0]["work_seconds"]), 0)
                    if edited_sections
                    else max(work_var.get(), 0)
                ),
                rest_seconds=max(rest_seconds, 0),
                transition_seconds=max(transition_seconds, 0),
                rounds=max(rounds_var.get(), 1),
                rest_between_rounds_seconds=max(round_rest_var.get(), 0),
            )

            return replace(
                editing_template,
                name=(
                    name_entry.get().strip()
                    if self._widget_exists(name_entry)
                    else editing_template.name
                )
                or editing_template.name,
                category=selected_category,
                training_type=selected_training_type,
                time_settings=edited_time_settings,
                exercises=edited_exercises,
                sections=edited_sections,
            )

        def refresh_duration_summary() -> None:
            estimated_template = build_edited_template()
            duration_value.configure(
                text=format_duration(active_duration_seconds(estimated_template))
            )
            summary_detail.configure(
                text=self._duration_summary_detail(estimated_template)
            )

        screen = self.make_screen()
        container = ctk.CTkScrollableFrame(
            screen,
            fg_color="transparent",
            scrollbar_button_color=COLOR_SURFACE_RAISED,
        )
        container.pack(fill="both", expand=True, padx=20, pady=18)
        self._connect_scrollable_area(container)

        self._render_top_bar(
            container,
            back_command=lambda: self.show_details(template),
        )

        ctk.CTkLabel(
            container,
            text=editor_title,
            text_color=COLOR_TEXT,
            font=ctk.CTkFont(size=30, weight="bold"),
            anchor="w",
        ).pack(fill="x", pady=(8, 4))
        ctk.CTkLabel(
            container,
            text="Common settings stay visible. Timing fields use steppers.",
            text_color=COLOR_MUTED,
            font=ctk.CTkFont(size=13),
            anchor="w",
            wraplength=330,
        ).pack(fill="x", pady=(0, 16))

        name_entry = self._entry_field(
            container, "Training name", editing_template.name
        )
        self._option_field(
            container,
            "Category",
            category_var,
            [category.value for category in TrainingCategory],
        )
        self._option_field(
            container,
            "Training type",
            training_type_var,
            [training_type.value for training_type in TrainingType],
        )

        summary_card = ctk.CTkFrame(
            container,
            fg_color=COLOR_SURFACE,
            corner_radius=18,
            border_width=1,
            border_color=COLOR_BORDER,
        )
        summary_card.pack(fill="x", pady=(16, 10))
        ctk.CTkLabel(
            summary_card,
            text="Estimated training length",
            text_color=COLOR_MUTED,
            font=ctk.CTkFont(size=12, weight="bold"),
            anchor="w",
        ).pack(fill="x", padx=16, pady=(14, 0))
        duration_value = ctk.CTkLabel(
            summary_card,
            text="",
            text_color=COLOR_PRIMARY,
            font=ctk.CTkFont(size=30, weight="bold"),
            anchor="w",
        )
        duration_value.pack(fill="x", padx=16, pady=(2, 0))
        summary_detail = ctk.CTkLabel(
            summary_card,
            text="",
            text_color=COLOR_MUTED,
            font=ctk.CTkFont(size=12),
            anchor="w",
        )
        summary_detail.pack(fill="x", padx=16, pady=(0, 14))

        if not uses_sections:
            two_column = ctk.CTkFrame(container, fg_color="transparent")
            two_column.pack(fill="x")
            two_column.grid_columnconfigure((0, 1), weight=1, uniform="fields")

            self._stepper_control(
                two_column,
                "Work",
                work_var,
                "sec",
                1,
                0,
                0,
                on_change=refresh_duration_summary,
                register_normalizer=stepper_normalizers.append,
            )
            self._stepper_control(
                two_column,
                "Rest",
                rest_var,
                "sec",
                1,
                0,
                1,
                on_change=refresh_duration_summary,
                register_normalizer=stepper_normalizers.append,
            )
            self._stepper_control(
                two_column,
                "Rounds",
                rounds_var,
                "",
                1,
                1,
                0,
                on_change=refresh_duration_summary,
                register_normalizer=stepper_normalizers.append,
            )
            self._stepper_control(
                two_column,
                "Round rest",
                round_rest_var,
                "sec",
                1,
                1,
                1,
                on_change=refresh_duration_summary,
                register_normalizer=stepper_normalizers.append,
            )
        refresh_duration_summary()

        editor_list_title = (
            f"{editing_template.section_label}s" if uses_sections else "Exercises"
        )
        ctk.CTkLabel(
            container,
            text=editor_list_title,
            text_color=COLOR_TEXT,
            font=ctk.CTkFont(size=16, weight="bold"),
            anchor="w",
        ).pack(fill="x", pady=(18, 8))

        exercise_frame = ctk.CTkFrame(
            container,
            fg_color=COLOR_SURFACE,
            corner_radius=18,
            border_width=1,
            border_color=COLOR_BORDER,
        )
        exercise_frame.pack(fill="x")

        section_frame = ctk.CTkFrame(
            container,
            fg_color=COLOR_SURFACE,
            corner_radius=18,
            border_width=1,
            border_color=COLOR_BORDER,
        )
        if uses_sections:
            exercise_frame.pack_forget()
            section_frame.pack(fill="x")

        def move_exercise(index: int, direction: int) -> None:
            sync_exercise_names()
            new_index = index + direction
            if new_index < 0 or new_index >= len(exercise_items):
                return
            exercise_items[index], exercise_items[new_index] = (
                exercise_items[new_index],
                exercise_items[index],
            )
            exercise_names[index], exercise_names[new_index] = (
                exercise_names[new_index],
                exercise_names[index],
            )
            render_exercise_rows()

        def delete_exercise(index: int) -> None:
            sync_exercise_names()
            del exercise_items[index]
            del exercise_names[index]
            render_exercise_rows()
            refresh_duration_summary()

        def add_exercise() -> None:
            sync_exercise_names()
            exercise_items.append(Exercise("New exercise"))
            exercise_names.append("New exercise")
            render_exercise_rows()
            refresh_duration_summary()

        def add_section() -> None:
            sync_section_state()
            max_sections = (
                15 if training_type_var.get() == TrainingType.CIRCUIT.value else 10
            )
            if len(section_states) >= max_sections:
                return
            section_states.append(
                {
                    "name": f"{editing_template.section_label} {len(section_states) + 1}",
                    "work_seconds": work_var.get(),
                    "rounds": 3,
                    "rest_between_exercises_seconds": 10,
                    "rest_between_rounds_seconds": 10,
                    "rest_after_section_seconds": 60,
                    "exercises": ["New exercise"],
                }
            )
            render_section_rows()
            refresh_duration_summary()

        def delete_section(section_index: int) -> None:
            sync_section_state()
            if len(section_states) <= 1:
                return
            del section_states[section_index]
            render_section_rows()
            refresh_duration_summary()

        def add_section_exercise(section_index: int) -> None:
            sync_section_state()
            raw_exercises = section_states[section_index]["exercises"]
            if not isinstance(raw_exercises, list) or len(raw_exercises) >= 10:
                return
            raw_exercises.append("New exercise")
            render_section_rows()
            refresh_duration_summary()

        def delete_section_exercise(section_index: int, exercise_index: int) -> None:
            sync_section_state()
            raw_exercises = section_states[section_index]["exercises"]
            if not isinstance(raw_exercises, list) or len(raw_exercises) <= 1:
                return
            del raw_exercises[exercise_index]
            render_section_rows()
            refresh_duration_summary()

        def render_exercise_rows() -> None:
            exercise_entries.clear()
            for child in exercise_frame.winfo_children():
                child.destroy()

            if not exercise_items:
                ctk.CTkLabel(
                    exercise_frame,
                    text="No exercises yet.",
                    text_color=COLOR_QUIET,
                    font=ctk.CTkFont(size=13),
                ).pack(fill="x", padx=12, pady=14)
                return

            for index, exercise in enumerate(exercise_items):
                row = ctk.CTkFrame(exercise_frame, fg_color="transparent")
                row.pack(fill="x", padx=12, pady=5)

                exercise_entry = ctk.CTkEntry(
                    row,
                    text_color=COLOR_TEXT,
                    fg_color=COLOR_SURFACE_RAISED,
                    border_color=COLOR_BORDER,
                    border_width=1,
                    corner_radius=12,
                    height=36,
                    font=ctk.CTkFont(size=14),
                )
                exercise_entry.insert(0, exercise_names[index])
                exercise_entry.pack(side="left", fill="x", expand=True)
                exercise_entries.append(exercise_entry)

                controls = ctk.CTkFrame(row, fg_color="transparent")
                controls.pack(side="right")

                self._exercise_control_button(
                    controls,
                    "↑",
                    lambda item_index=index: move_exercise(item_index, -1),
                    is_disabled=index == 0,
                )
                self._exercise_control_button(
                    controls,
                    "↓",
                    lambda item_index=index: move_exercise(item_index, 1),
                    is_disabled=index == len(exercise_items) - 1,
                )
                self._exercise_control_button(
                    controls,
                    "Delete",
                    lambda item_index=index: delete_exercise(item_index),
                    text_color=COLOR_DANGER,
                    width=58,
                )

        def render_section_rows() -> None:
            section_name_entries.clear()
            section_exercise_entries.clear()
            for child in section_frame.winfo_children():
                child.destroy()

            for section_index, section_state in enumerate(section_states):
                section_card = ctk.CTkFrame(
                    section_frame,
                    fg_color="transparent",
                    border_width=1,
                    border_color=COLOR_BORDER,
                    corner_radius=14,
                )
                section_card.pack(fill="x", padx=10, pady=8)

                header = ctk.CTkFrame(section_card, fg_color="transparent")
                header.pack(fill="x", padx=10, pady=(10, 6))

                section_entry = ctk.CTkEntry(
                    header,
                    text_color=COLOR_TEXT,
                    fg_color=COLOR_SURFACE_RAISED,
                    border_color=COLOR_BORDER,
                    border_width=1,
                    corner_radius=12,
                    height=38,
                    font=ctk.CTkFont(size=14, weight="bold"),
                )
                section_entry.insert(0, str(section_state["name"]))
                section_entry.pack(side="left", fill="x", expand=True)
                section_name_entries.append(section_entry)

                self._exercise_control_button(
                    header,
                    "Delete",
                    lambda item_index=section_index: delete_section(item_index),
                    text_color=COLOR_DANGER,
                    width=58,
                    is_disabled=len(section_states) <= 1,
                )

                field_grid = ctk.CTkFrame(section_card, fg_color="transparent")
                field_grid.pack(fill="x", padx=5, pady=(2, 6))
                field_grid.grid_columnconfigure((0, 1), weight=1, uniform="section")

                section_work_var = ctk.IntVar(value=int(section_state["work_seconds"]))
                section_rounds_var = ctk.IntVar(value=int(section_state["rounds"]))
                exercise_rest_var = ctk.IntVar(
                    value=int(section_state["rest_between_exercises_seconds"])
                )
                round_rest_section_var = ctk.IntVar(
                    value=int(section_state["rest_between_rounds_seconds"])
                )

                def sync_numeric(
                    state: dict[str, object],
                    work_variable: ctk.IntVar = section_work_var,
                    rounds_variable: ctk.IntVar = section_rounds_var,
                    exercise_rest_variable: ctk.IntVar = exercise_rest_var,
                    round_rest_variable: ctk.IntVar = round_rest_section_var,
                ) -> None:
                    state["work_seconds"] = work_variable.get()
                    state["rounds"] = rounds_variable.get()
                    state["rest_between_exercises_seconds"] = (
                        exercise_rest_variable.get()
                    )
                    state["rest_between_rounds_seconds"] = round_rest_variable.get()
                    refresh_duration_summary()

                self._stepper_control(
                    field_grid,
                    "Work",
                    section_work_var,
                    "sec",
                    1,
                    0,
                    0,
                    on_change=lambda state=section_state, handler=sync_numeric: handler(
                        state
                    ),
                    register_normalizer=stepper_normalizers.append,
                )
                self._stepper_control(
                    field_grid,
                    "Rounds",
                    section_rounds_var,
                    "",
                    1,
                    0,
                    1,
                    on_change=lambda state=section_state, handler=sync_numeric: handler(
                        state
                    ),
                    register_normalizer=stepper_normalizers.append,
                )
                self._stepper_control(
                    field_grid,
                    "Exercise rest",
                    exercise_rest_var,
                    "sec",
                    1,
                    1,
                    0,
                    on_change=lambda state=section_state, handler=sync_numeric: handler(
                        state
                    ),
                    register_normalizer=stepper_normalizers.append,
                )
                self._stepper_control(
                    field_grid,
                    "Round rest",
                    round_rest_section_var,
                    "sec",
                    1,
                    1,
                    1,
                    on_change=lambda state=section_state, handler=sync_numeric: handler(
                        state
                    ),
                    register_normalizer=stepper_normalizers.append,
                )

                ctk.CTkLabel(
                    section_card,
                    text="Exercises",
                    text_color=COLOR_MUTED,
                    font=ctk.CTkFont(size=12, weight="bold"),
                    anchor="w",
                ).pack(fill="x", padx=12, pady=(4, 2))

                raw_exercises = section_state["exercises"]
                exercise_names_for_section = (
                    raw_exercises if isinstance(raw_exercises, list) else []
                )
                exercise_entry_group: list[ctk.CTkEntry] = []
                for exercise_index, exercise_name in enumerate(
                    exercise_names_for_section
                ):
                    row = ctk.CTkFrame(section_card, fg_color="transparent")
                    row.pack(fill="x", padx=12, pady=4)
                    exercise_entry = ctk.CTkEntry(
                        row,
                        text_color=COLOR_TEXT,
                        fg_color=COLOR_SURFACE_RAISED,
                        border_color=COLOR_BORDER,
                        border_width=1,
                        corner_radius=12,
                        height=34,
                        font=ctk.CTkFont(size=13),
                    )
                    exercise_entry.insert(0, str(exercise_name))
                    exercise_entry.pack(side="left", fill="x", expand=True)
                    exercise_entry_group.append(exercise_entry)
                    self._exercise_control_button(
                        row,
                        "Delete",
                        lambda section_item=section_index, exercise_item=exercise_index: (
                            delete_section_exercise(section_item, exercise_item)
                        ),
                        text_color=COLOR_DANGER,
                        width=58,
                        is_disabled=len(exercise_names_for_section) <= 1,
                    )

                section_exercise_entries.append(exercise_entry_group)
                ctk.CTkButton(
                    section_card,
                    text="Add exercise",
                    height=38,
                    corner_radius=14,
                    fg_color=COLOR_SURFACE_RAISED,
                    hover_color=COLOR_PRIMARY,
                    border_width=1,
                    border_color=COLOR_BORDER,
                    text_color=COLOR_TEXT,
                    font=ctk.CTkFont(size=13, weight="bold"),
                    command=lambda item_index=section_index: add_section_exercise(
                        item_index
                    ),
                ).pack(fill="x", padx=12, pady=(6, 12))

                if section_index < len(section_states) - 1:
                    next_section_name = str(section_states[section_index + 1]["name"])
                    rest_bridge = ctk.CTkFrame(
                        section_frame,
                        fg_color=COLOR_SURFACE_REST,
                        border_width=1,
                        border_color=COLOR_BORDER,
                        corner_radius=14,
                    )
                    rest_bridge.pack(fill="x", padx=10, pady=(0, 4))

                    ctk.CTkLabel(
                        rest_bridge,
                        text=(
                            f"{editing_template.section_label} rest "
                            f"before {next_section_name}"
                        ),
                        text_color=COLOR_MUTED,
                        font=ctk.CTkFont(size=12, weight="bold"),
                        anchor="w",
                    ).pack(fill="x", padx=12, pady=(10, 0))

                    section_rest_var = ctk.IntVar(
                        value=int(section_state["rest_after_section_seconds"])
                    )

                    def sync_section_rest(
                        state: dict[str, object],
                        rest_variable: ctk.IntVar = section_rest_var,
                    ) -> None:
                        state["rest_after_section_seconds"] = rest_variable.get()
                        refresh_duration_summary()

                    rest_field = ctk.CTkFrame(rest_bridge, fg_color="transparent")
                    rest_field.pack(fill="x", padx=7, pady=(2, 8))
                    rest_field.grid_columnconfigure(0, weight=1)
                    self._stepper_control(
                        rest_field,
                        f"{editing_template.section_label} rest",
                        section_rest_var,
                        "sec",
                        1,
                        0,
                        0,
                        on_change=lambda state=section_state, handler=sync_section_rest: (
                            handler(state)
                        ),
                        register_normalizer=stepper_normalizers.append,
                    )

        if uses_sections:
            render_section_rows()
        else:
            render_exercise_rows()

        def save_current_template() -> None:
            for normalize_stepper in stepper_normalizers:
                normalize_stepper()
            self._save_template(template, build_edited_template(), is_duplicate)

        ctk.CTkButton(
            container,
            text=f"Add {editing_template.section_label}"
            if uses_sections
            else "Add exercise",
            height=48,
            corner_radius=16,
            fg_color=COLOR_SURFACE,
            hover_color=COLOR_SURFACE_RAISED,
            border_width=1,
            border_color=COLOR_BORDER,
            text_color=COLOR_TEXT,
            font=ctk.CTkFont(size=14, weight="bold"),
            command=add_section if uses_sections else add_exercise,
        ).pack(fill="x", pady=(18, 10))

        ctk.CTkButton(
            container,
            text=save_label,
            height=54,
            corner_radius=16,
            fg_color=COLOR_PRIMARY,
            hover_color="#65E6A4",
            text_color="#08130D",
            font=ctk.CTkFont(size=15, weight="bold"),
            command=save_current_template,
        ).pack(fill="x", pady=(0, 10))

    def _exercise_control_button(
        self,
        parent: ctk.CTkFrame,
        text: str,
        command: Callable[[], None],
        text_color: str = COLOR_TEXT,
        width: int = 34,
        is_disabled: bool = False,
    ) -> None:
        ctk.CTkButton(
            parent,
            text=text,
            width=width,
            height=34,
            fg_color=COLOR_SURFACE_RAISED,
            hover_color=COLOR_PRIMARY,
            border_width=1,
            border_color=COLOR_BORDER,
            text_color=text_color,
            font=ctk.CTkFont(size=12, weight="bold"),
            state="disabled" if is_disabled else "normal",
            command=command,
        ).pack(side="left", padx=(4, 0))

    def _field_label(self, parent: ctk.CTkFrame, label: str) -> None:
        ctk.CTkLabel(
            parent,
            text=label,
            text_color=COLOR_MUTED,
            font=ctk.CTkFont(size=12, weight="bold"),
            anchor="w",
        ).pack(fill="x", pady=(8, 6))

    def _entry_field(
        self, parent: ctk.CTkFrame, label: str, initial_value: str
    ) -> ctk.CTkEntry:
        self._field_label(parent, label)
        entry = ctk.CTkEntry(
            parent,
            height=46,
            fg_color=COLOR_SURFACE,
            corner_radius=14,
            border_width=1,
            border_color=COLOR_BORDER,
            text_color=COLOR_TEXT,
            font=ctk.CTkFont(size=14),
        )
        entry.insert(0, initial_value)
        entry.pack(fill="x")
        return entry

    @staticmethod
    def _widget_exists(widget: ctk.CTkBaseClass) -> bool:
        try:
            return bool(widget.winfo_exists())
        except TclError:
            return False

    def _option_field(
        self,
        parent: ctk.CTkFrame,
        label: str,
        variable: ctk.StringVar,
        values: list[str],
    ) -> None:
        self._field_label(parent, label)
        ctk.CTkOptionMenu(
            parent,
            height=46,
            fg_color=COLOR_SURFACE,
            button_color=COLOR_SURFACE_RAISED,
            button_hover_color=COLOR_PRIMARY,
            dropdown_fg_color=COLOR_SURFACE,
            dropdown_hover_color=COLOR_SURFACE_RAISED,
            dropdown_text_color=COLOR_TEXT,
            text_color=COLOR_TEXT,
            font=ctk.CTkFont(size=14),
            corner_radius=14,
            values=values,
            variable=variable,
        ).pack(fill="x")

    def _stepper_control(
        self,
        parent: ctk.CTkFrame,
        label: str,
        variable: ctk.IntVar,
        unit: str,
        step: int,
        row: int,
        column: int,
        on_change: Callable[[], None] | None = None,
        register_normalizer: Callable[[Callable[[], None]], None] | None = None,
    ) -> None:
        field = ctk.CTkFrame(parent, fg_color="transparent")
        field.grid(row=row, column=column, sticky="ew", padx=5, pady=7)
        ctk.CTkLabel(
            field,
            text=label,
            text_color=COLOR_MUTED,
            font=ctk.CTkFont(size=12, weight="bold"),
            anchor="w",
        ).pack(fill="x", pady=(0, 6))

        stepper = ctk.CTkFrame(
            field,
            fg_color=COLOR_SURFACE,
            corner_radius=14,
            border_width=1,
            border_color=COLOR_BORDER,
        )
        stepper.pack(fill="x")
        repeat_after_id: str | None = None

        value_entry = ctk.CTkEntry(
            stepper,
            text_color=COLOR_TEXT,
            fg_color=COLOR_SURFACE,
            border_width=0,
            justify="center",
            width=56,
            font=ctk.CTkFont(size=13, weight="bold"),
        )
        value_entry.insert(0, str(variable.get()))

        def set_entry_value(value: int) -> None:
            if not self._widget_exists(value_entry):
                return
            value_entry.delete(0, "end")
            value_entry.insert(0, str(value))

        def normalize_input() -> None:
            if not self._widget_exists(value_entry):
                return
            minimum = 1 if label == "Rounds" else 0
            try:
                entered_value = int(value_entry.get())
            except ValueError:
                entered_value = variable.get()

            variable.set(max(entered_value, minimum))
            set_entry_value(variable.get())
            if on_change is not None:
                on_change()

        if register_normalizer is not None:
            register_normalizer(normalize_input)

        def change_value(delta: int) -> None:
            minimum = 1 if label == "Rounds" else 0
            variable.set(max(variable.get() + delta, minimum))
            set_entry_value(variable.get())
            if on_change is not None:
                on_change()

        def stop_repeat() -> None:
            nonlocal repeat_after_id
            if repeat_after_id is not None:
                self.after_cancel(repeat_after_id)
                repeat_after_id = None

        def start_repeat(delta: int) -> None:
            nonlocal repeat_after_id
            stop_repeat()
            change_value(delta)

            def repeat() -> None:
                nonlocal repeat_after_id
                change_value(delta)
                repeat_after_id = self.after(90, repeat)

            repeat_after_id = self.after(350, repeat)

        minus_button = ctk.CTkButton(
            stepper,
            text="-",
            width=36,
            height=44,
            fg_color=COLOR_SURFACE_RAISED,
            hover_color=COLOR_PRIMARY,
            text_color=COLOR_TEXT,
            font=ctk.CTkFont(size=18, weight="bold"),
        )
        minus_button.pack(side="left")
        minus_button.bind("<ButtonPress-1>", lambda _event: start_repeat(-step))
        minus_button.bind("<ButtonRelease-1>", lambda _event: stop_repeat())
        minus_button.bind("<Leave>", lambda _event: stop_repeat())

        value_entry.pack(side="left", fill="x", expand=True)
        value_entry.bind("<Return>", lambda _event: normalize_input())
        value_entry.bind("<FocusOut>", lambda _event: normalize_input())

        if unit:
            ctk.CTkLabel(
                stepper,
                text=unit,
                text_color=COLOR_MUTED,
                font=ctk.CTkFont(size=11, weight="bold"),
            ).pack(side="left", padx=(0, 6))

        plus_button = ctk.CTkButton(
            stepper,
            text="+",
            width=36,
            height=44,
            fg_color=COLOR_SURFACE_RAISED,
            hover_color=COLOR_PRIMARY,
            text_color=COLOR_TEXT,
            font=ctk.CTkFont(size=18, weight="bold"),
        )
        plus_button.pack(side="left")
        plus_button.bind("<ButtonPress-1>", lambda _event: start_repeat(step))
        plus_button.bind("<ButtonRelease-1>", lambda _event: stop_repeat())
        plus_button.bind("<Leave>", lambda _event: stop_repeat())

    @staticmethod
    def _format_stepper_value(value: int, unit: str) -> str:
        return f"{value} {unit}".strip()

    def show_workout_results(
        self, template: WorkoutTemplate, finished_early: bool = False
    ) -> None:
        render_workout_results(self, template, finished_early)

    def show_active_timer(self, template: WorkoutTemplate) -> None:
        render_active_timer(self, template)

    def show_sound_settings(self) -> None:
        render_sound_settings(self)

    def _schedule_timer_tick(self, render: Callable[[], None]) -> None:
        if (
            self.timer_running
            and self.active_timer is not None
            and not self.active_timer.is_complete
            and self.timer_after_id is None
        ):
            self.timer_after_id = self.after(1000, lambda: self._timer_tick(render))

    def _cancel_timer_tick(self) -> None:
        if self.timer_after_id is None:
            return

        try:
            self.after_cancel(self.timer_after_id)
        except TclError:
            pass
        self.timer_after_id = None

    def _timer_tick(self, render: Callable[[], None]) -> None:
        self.timer_after_id = None
        if self.active_timer is not None and self.timer_running:
            previous_snapshot = self.active_timer.snapshot()
            snapshot = self.active_timer.tick()
            if snapshot.segment_index != previous_snapshot.segment_index:
                self._stop_active_sounds()
                self._play_sound_cues(
                    snapshot,
                    cues=transition_sound_cues_for_snapshots(
                        previous_snapshot, snapshot
                    ),
                )
            self._play_sound_cues(snapshot)
            render()
        self._schedule_timer_tick(render)

    def _skip_timer_segment(self) -> None:
        if self.active_timer is not None:
            self._stop_active_sounds()
            snapshot = self.active_timer.skip()
            self.played_sound_cues.clear()
            self._play_sound_cues(snapshot)
            if self.timer_render_callback is not None:
                self.timer_render_callback()

    def _reset_active_timer(self) -> None:
        if self.active_timer is not None:
            self._cancel_timer_tick()
            self._stop_active_sounds()
            self.active_timer.reset()
            self.timer_running = False
            self.played_sound_cues.clear()
            if self.timer_render_callback is not None:
                self.timer_render_callback()

    def _play_sound_cues(
        self,
        snapshot: TimerSnapshot,
        cues: tuple[SoundCue, ...] = (),
        replay: bool = False,
    ) -> None:
        for cue in cues or sound_cues_for_snapshot(snapshot):
            cue_key = (snapshot.segment_index, snapshot.seconds_remaining, cue.value)
            if not replay and cue_key in self.played_sound_cues:
                continue

            self.played_sound_cues.add(cue_key)
            custom_sound_path = custom_sound_path_for_sound_cue(cue)
            if custom_sound_path is not None:
                self._play_custom_sound_file(
                    custom_sound_path,
                    bell_pattern_for_sound_cue(cue),
                    custom_sound_volume_for_sound_cue(cue),
                )
                continue

            voice_message = voice_message_for_sound_cue(cue)
            if voice_message is not None:
                self._speak_native_message(
                    voice_message, bell_pattern_for_sound_cue(cue)
                )
                continue

            native_sound_sequence = native_sound_sequence_for_sound_cue(cue)
            if native_sound_sequence:
                self._play_native_sound_sequence(
                    native_sound_sequence, bell_pattern_for_sound_cue(cue)
                )
                continue

            native_sound_name = native_sound_name_for_sound_cue(cue)
            if native_sound_name is not None:
                self._play_native_sound(
                    native_sound_name, bell_pattern_for_sound_cue(cue)
                )
            else:
                self._play_bell_pattern(bell_pattern_for_sound_cue(cue))

    def _play_resume_sound_cues(self) -> None:
        if self.active_timer is None:
            return

        snapshot = self.active_timer.snapshot()
        self._play_sound_cues(
            snapshot,
            cues=resume_sound_cues_for_snapshot(snapshot),
            replay=True,
        )

    def _speak_native_message(
        self, message: str, fallback_pattern_delays_ms: tuple[int, ...]
    ) -> None:
        voice_path = self.voice_message_paths.get(message)
        if sys.platform == "darwin" and voice_path is not None and voice_path.exists():
            try:
                self._start_afplay(voice_path)
                return
            except OSError:
                pass

        self._play_bell_pattern(fallback_pattern_delays_ms)

    def _prepare_voice_messages(self) -> None:
        if sys.platform != "darwin":
            return

        voice_dir = Path(tempfile.gettempdir()) / "rails_fitness_timer_voice"
        try:
            voice_dir.mkdir(parents=True, exist_ok=True)
        except OSError:
            return

        for cue in VOICE_CUES_TO_PREPARE:
            message = voice_message_for_sound_cue(cue)
            if message is None:
                continue

            voice_path = voice_dir / f"{cue.value}.aiff"
            if not voice_path.exists():
                try:
                    subprocess.run(
                        ("say", "-o", str(voice_path), message),
                        check=True,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                    )
                except OSError, subprocess.SubprocessError:
                    continue

            if voice_path.exists():
                self.voice_message_paths[message] = voice_path

    def _play_native_sound_sequence(
        self,
        sound_sequence: tuple[tuple[str, int], ...],
        fallback_pattern_delays_ms: tuple[int, ...],
    ) -> None:
        if sys.platform != "darwin":
            self._play_bell_pattern(fallback_pattern_delays_ms)
            return

        played_any_sound = False
        for sound_name, delay_ms in sound_sequence:
            sound_path = Path(f"/System/Library/Sounds/{sound_name}.aiff")
            if not sound_path.exists():
                continue

            self._schedule_sound_callback(
                delay_ms,
                lambda path=sound_path: self._start_afplay(path),
            )
            played_any_sound = True

        if not played_any_sound:
            self._play_bell_pattern(fallback_pattern_delays_ms)

    def _play_custom_sound_file(
        self,
        sound_path: Path,
        fallback_pattern_delays_ms: tuple[int, ...],
        volume: str | None = None,
    ) -> None:
        if sys.platform == "darwin" and sound_path.exists():
            try:
                self._stop_active_sounds()
                self._start_afplay(sound_path, volume)
                return
            except OSError:
                pass

        self._play_bell_pattern(fallback_pattern_delays_ms)

    def _play_bell_pattern(self, pattern_delays_ms: tuple[int, ...]) -> None:
        for delay_ms in pattern_delays_ms:
            self._schedule_sound_callback(delay_ms, self.bell)

    def _play_native_sound(
        self, sound_name: str, fallback_pattern_delays_ms: tuple[int, ...]
    ) -> None:
        if sys.platform == "darwin":
            sound_path = Path(f"/System/Library/Sounds/{sound_name}.aiff")
            if sound_path.exists():
                try:
                    self._start_afplay(sound_path)
                    return
                except OSError:
                    pass

        self._play_bell_pattern(fallback_pattern_delays_ms)

    def _start_afplay(self, sound_path: Path, volume: str | None = None) -> None:
        self._clear_finished_sound_processes()
        process = subprocess.Popen(
            ("afplay", "-v", volume or NATIVE_SOUND_VOLUME, str(sound_path))
        )
        self.sound_processes.append(process)

    def _schedule_sound_callback(
        self, delay_ms: int, callback: Callable[[], None]
    ) -> None:
        after_id = ""

        def run_callback() -> None:
            if after_id in self.sound_after_ids:
                self.sound_after_ids.remove(after_id)
            callback()

        after_id = self.after(delay_ms, run_callback)
        self.sound_after_ids.append(after_id)

    def _clear_finished_sound_processes(self) -> None:
        self.sound_processes = [
            process for process in self.sound_processes if process.poll() is None
        ]

    def _stop_active_sounds(self) -> None:
        for after_id in self.sound_after_ids:
            try:
                self.after_cancel(after_id)
            except TclError:
                pass
        self.sound_after_ids.clear()

        for process in self.sound_processes:
            if process.poll() is None:
                process.terminate()
        self.sound_processes.clear()

    def _timer_action_button(
        self,
        parent: ctk.CTkFrame,
        text: str,
        command: Callable[[], None],
        column: int,
    ) -> None:
        ctk.CTkButton(
            parent,
            text=text,
            height=44,
            fg_color=COLOR_SURFACE,
            hover_color=COLOR_SURFACE_RAISED,
            border_width=1,
            border_color=COLOR_BORDER,
            text_color=COLOR_TEXT,
            font=ctk.CTkFont(size=12, weight="bold"),
            command=command,
        ).grid(row=0, column=column, sticky="ew", padx=4)


def main() -> None:
    app = RailFitnessTimerApp()
    app.mainloop()


if __name__ == "__main__":
    main()
