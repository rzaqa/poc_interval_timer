from __future__ import annotations

from typing import Any

import customtkinter as ctk

from rails_fitness_timer.sound_settings import (
    AVAILABLE_NATIVE_SOUND_NAMES,
    SoundCue,
    SoundMode,
    project_relative_sound_path,
    resolve_custom_sound_path,
    selected_custom_sound_files,
    sound_event_settings_for_cue,
    update_custom_sound_for_cue,
    update_native_sound_for_cue,
    update_sound_enabled,
)
from rails_fitness_timer.ui.theme import (
    COLOR_BORDER,
    COLOR_MUTED,
    COLOR_PRIMARY,
    COLOR_QUIET,
    COLOR_SURFACE,
    COLOR_SURFACE_RAISED,
    COLOR_TEXT,
)


SOUND_SETTING_EVENTS = (
    (
        SoundCue.PREPARATION_START,
        "Preparation countdown",
        "10-second countdown before the first exercise starts.",
    ),
    (
        SoundCue.FINAL_COUNTDOWN,
        "Work last 3 seconds",
        "Countdown at the end of each work interval.",
    ),
    (
        SoundCue.REST_COUNTDOWN,
        "Rest last 10 seconds",
        "Countdown at the end of rest.",
    ),
    (
        SoundCue.WORK_MIDPOINT,
        "Interval midpoint",
        "Signal when the work interval reaches the middle.",
    ),
    (
        SoundCue.EXERCISE_COMPLETE,
        "Exercise complete",
        "Signal when a work interval ends before rest.",
    ),
    (
        SoundCue.FIRST_EXERCISE_START,
        "First exercise",
        "Start cue for the first exercise.",
    ),
    (
        SoundCue.ROUND_START,
        "Round start",
        "Cue when a new round starts.",
    ),
    (
        SoundCue.LAST_ROUND_START,
        "Last round",
        "Cue when the final round starts.",
    ),
    (
        SoundCue.LAST_EXERCISE_START,
        "Last exercise",
        "Cue when the final exercise starts.",
    ),
    (
        SoundCue.WORKOUT_COMPLETE,
        "Workout complete",
        "Signal after the workout is complete.",
    ),
)

SELECTABLE_NATIVE_SOUNDS = (
    "Ping",
    "Bottle",
    "Basso",
    "Sosumi",
    "Pop",
    "Glass",
    "Tink",
    "Funk",
    "Morse",
    "Submarine",
    "Hero",
)

NATIVE_OPTION_PREFIX = "Native · "
CUSTOM_OPTION_PREFIX = "Selected · "


def render_sound_settings(app: Any) -> None:
    screen = app.make_screen()
    container = ctk.CTkScrollableFrame(
        screen,
        fg_color="transparent",
        scrollbar_button_color=COLOR_SURFACE_RAISED,
    )
    container.pack(fill="both", expand=True, padx=20, pady=18)
    app._connect_scrollable_area(container)
    app._render_top_bar(container, back_command=app.show_templates)

    ctk.CTkLabel(
        container,
        text="Sound settings",
        text_color=COLOR_TEXT,
        font=ctk.CTkFont(size=30, weight="bold"),
        anchor="w",
    ).pack(fill="x", pady=(8, 4))
    ctk.CTkLabel(
        container,
        text="Global sound choices for every workout template.",
        text_color=COLOR_MUTED,
        font=ctk.CTkFont(size=13),
        anchor="w",
        wraplength=330,
    ).pack(fill="x", pady=(0, 16))

    for cue, title, subtitle in SOUND_SETTING_EVENTS:
        _sound_event_card(app, container, cue, title, subtitle)


def _sound_event_card(
    app: Any,
    parent: ctk.CTkFrame,
    cue: SoundCue,
    title: str,
    subtitle: str,
) -> None:
    settings = sound_event_settings_for_cue(cue)
    sound_names = tuple(
        sound_name
        for sound_name in SELECTABLE_NATIVE_SOUNDS
        if sound_name in AVAILABLE_NATIVE_SOUND_NAMES
    )
    native_options = {
        f"{NATIVE_OPTION_PREFIX}{sound_name}": sound_name for sound_name in sound_names
    }
    custom_options = {
        f"{CUSTOM_OPTION_PREFIX}{sound_path.name}": project_relative_sound_path(
            sound_path
        )
        for sound_path in selected_custom_sound_files()
    }
    sound_options = native_options | custom_options
    selected_sound = ctk.StringVar(
        value=_selected_option_value(settings, native_options, custom_options)
    )
    enabled_var = ctk.BooleanVar(value=settings.enabled)
    status_var = ctk.StringVar(value=_status_text(cue))

    card = ctk.CTkFrame(
        parent,
        fg_color=COLOR_SURFACE,
        corner_radius=18,
        border_width=1,
        border_color=COLOR_BORDER,
    )
    card.pack(fill="x", pady=(0, 12))

    header = ctk.CTkFrame(card, fg_color="transparent")
    header.pack(fill="x", padx=14, pady=(14, 8))

    title_area = ctk.CTkFrame(header, fg_color="transparent")
    title_area.pack(side="left", fill="x", expand=True)

    ctk.CTkLabel(
        title_area,
        text=title,
        text_color=COLOR_TEXT,
        font=ctk.CTkFont(size=16, weight="bold"),
        anchor="w",
    ).pack(fill="x")
    ctk.CTkLabel(
        title_area,
        text=subtitle,
        text_color=COLOR_MUTED,
        font=ctk.CTkFont(size=12),
        anchor="w",
        wraplength=230,
    ).pack(fill="x", pady=(3, 0))

    def apply_enabled_state() -> None:
        update_sound_enabled(cue, enabled_var.get())
        status_var.set(_status_text(cue))

    ctk.CTkSwitch(
        header,
        text="",
        width=44,
        button_color=COLOR_TEXT,
        progress_color=COLOR_PRIMARY,
        fg_color=COLOR_SURFACE_RAISED,
        variable=enabled_var,
        command=apply_enabled_state,
    ).pack(side="right", padx=(10, 0))

    controls = ctk.CTkFrame(card, fg_color="transparent")
    controls.pack(fill="x", padx=14, pady=(0, 14))
    controls.grid_columnconfigure(0, weight=1)

    def apply_selected_sound(selected_value: str) -> None:
        selected_sound.set(selected_value)
        enabled_var.set(True)
        if selected_value in native_options:
            update_native_sound_for_cue(cue, native_options[selected_value])
        elif selected_value in custom_options:
            update_custom_sound_for_cue(cue, custom_options[selected_value])
        status_var.set(_status_text(cue))

    ctk.CTkOptionMenu(
        controls,
        height=42,
        fg_color=COLOR_SURFACE_RAISED,
        button_color=COLOR_SURFACE_RAISED,
        button_hover_color=COLOR_PRIMARY,
        dropdown_fg_color=COLOR_SURFACE,
        dropdown_hover_color=COLOR_SURFACE_RAISED,
        dropdown_text_color=COLOR_TEXT,
        text_color=COLOR_TEXT,
        font=ctk.CTkFont(size=14),
        corner_radius=14,
        values=list(sound_options),
        variable=selected_sound,
        command=apply_selected_sound,
    ).grid(row=0, column=0, sticky="ew", padx=(0, 8))

    def preview_sound() -> None:
        settings_to_preview = sound_event_settings_for_cue(cue)
        if settings_to_preview.mode == SoundMode.CUSTOM_FILE:
            sound_path = resolve_custom_sound_path(
                settings_to_preview.custom_sound_path
            )
            if sound_path is not None:
                app._play_custom_sound_file(
                    sound_path,
                    settings_to_preview.fallback_bell_pattern,
                    settings_to_preview.custom_sound_volume,
                )
                return

        if settings_to_preview.native_sound_name is not None:
            app._play_native_sound(
                settings_to_preview.native_sound_name,
                settings_to_preview.fallback_bell_pattern,
            )
            return

        app._play_bell_pattern(settings_to_preview.fallback_bell_pattern)

    ctk.CTkButton(
        controls,
        text="Preview",
        width=86,
        height=42,
        fg_color=COLOR_SURFACE_RAISED,
        hover_color=COLOR_PRIMARY,
        border_width=1,
        border_color=COLOR_BORDER,
        text_color=COLOR_TEXT,
        font=ctk.CTkFont(size=12, weight="bold"),
        command=preview_sound,
    ).grid(row=0, column=1, sticky="e")

    ctk.CTkLabel(
        card,
        textvariable=status_var,
        text_color=COLOR_QUIET,
        font=ctk.CTkFont(size=11),
        anchor="w",
    ).pack(fill="x", padx=14, pady=(0, 12))


def _selected_option_value(
    settings,
    native_options: dict[str, str],
    custom_options: dict[str, str],
) -> str:
    if settings.mode == SoundMode.CUSTOM_FILE and settings.custom_sound_path:
        for label, sound_path in custom_options.items():
            if sound_path == settings.custom_sound_path:
                return label

    if settings.native_sound_name:
        for label, sound_name in native_options.items():
            if sound_name == settings.native_sound_name:
                return label

    return next(iter(native_options))


def _status_text(cue: SoundCue) -> str:
    settings = sound_event_settings_for_cue(cue)
    if not settings.enabled:
        return "Disabled"
    if settings.mode == SoundMode.CUSTOM_FILE and settings.custom_sound_path:
        return f"Current: {settings.mode.value} · {settings.custom_sound_path}"
    if settings.mode == SoundMode.VOICE and settings.voice_message:
        return f"Current: {settings.mode.value} · {settings.voice_message}"
    if settings.native_sound_name:
        return f"Current: {settings.mode.value} · {settings.native_sound_name}"
    return f"Current: {settings.mode.value}"
