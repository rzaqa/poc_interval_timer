from __future__ import annotations

from typing import Any

import customtkinter as ctk

from rails_fitness_timer.sound_settings import (
    AVAILABLE_NATIVE_SOUND_NAMES,
    SoundCue,
    SoundMode,
    sound_event_settings_for_cue,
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
        SoundCue.PREPARATION_COUNTDOWN,
        "Preparation countdown",
        "Signal five seconds before the first exercise starts.",
    ),
    (
        SoundCue.FINAL_COUNTDOWN,
        "Last 3 seconds",
        "Countdown at the end of each work interval.",
    ),
    (
        SoundCue.REST_COUNTDOWN,
        "Rest countdown",
        "Signal during the last five seconds of rest.",
    ),
    (
        SoundCue.WORK_MIDPOINT,
        "Interval midpoint",
        "Signal when the work interval reaches the middle.",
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
    "Pop",
    "Glass",
    "Tink",
    "Funk",
    "Morse",
    "Submarine",
    "Hero",
)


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
    selected_sound = ctk.StringVar(
        value=settings.native_sound_name
        if settings.native_sound_name in sound_names
        else sound_names[0]
    )
    enabled_var = ctk.BooleanVar(value=settings.enabled)
    status_var = ctk.StringVar(value=_status_text(cue, selected_sound.get()))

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
        status_var.set(_status_text(cue, selected_sound.get()))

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
        update_native_sound_for_cue(cue, selected_value)
        status_var.set(_status_text(cue, selected_value))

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
        values=list(sound_names),
        variable=selected_sound,
        command=apply_selected_sound,
    ).grid(row=0, column=0, sticky="ew", padx=(0, 8))

    def preview_sound() -> None:
        settings_to_preview = sound_event_settings_for_cue(cue)
        app._play_native_sound(
            selected_sound.get(),
            settings_to_preview.fallback_bell_pattern,
        )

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


def _status_text(cue: SoundCue, selected_sound: str) -> str:
    settings = sound_event_settings_for_cue(cue)
    if not settings.enabled:
        return "Disabled"
    if settings.mode == SoundMode.VOICE and settings.voice_message:
        return f"Current: {settings.mode.value} · {settings.voice_message} · sound: {selected_sound}"
    return f"Current: {settings.mode.value} · {selected_sound}"
