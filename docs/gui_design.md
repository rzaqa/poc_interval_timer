# Rail's Fitness Timer: GUI Visual Design

## Design Direction

The interface should feel like a focused fitness tool: modern, clean, readable, and fast to use while training. It should avoid marketing-style screens, ads, hidden menus, and overloaded forms.

Primary design principles:

- Start from templates, not settings.
- Keep the main action visible on every screen.
- Use large timer typography during workouts.
- Show the next exercise before the user needs it.
- Use color to communicate workout phase.
- Keep editing structured and calm.

## Visual Language

### Layout

The prototype uses a portrait mobile layout:

- Width target: 390 px.
- Main content padding: 20 px.
- Rounded panels: 16 px.
- Large tap targets: at least 48 px high.
- Bottom primary action where useful.

### Colors

| Purpose | Color |
| --- | --- |
| App background | `#0F1720` |
| Surface/card | `#17212E` |
| Raised surface | `#1E2A39` |
| Primary text | `#F8FAFC` |
| Secondary text | `#AAB6C5` |
| Muted text | `#708096` |
| Primary action | `#39D98A` |
| Work phase | `#39D98A` |
| Rest phase | `#F6B94B` |
| Warm-up / prepare | `#5BA7FF` |
| Finish / complete | `#D7DEE8` |
| Destructive action | `#FF6B6B` |

### Typography

- App title: bold, 28-32 px.
- Section headings: bold, 18-20 px.
- Body: 14-16 px.
- Timer digits: bold, 72-88 px.
- Small metadata: 12-13 px.

## Screen 1: Templates

Purpose: choose a workout template.

Main elements:

- Header with product name.
- Short tab/filter row for template groups.
- Template cards.
- Floating or bottom action to create a custom template.

Each card shows:

- Template name.
- Category, such as Cardio, Strength, Recovery, Skill, or Mixed.
- Training type, such as HIIT, Circuit Training, Tabata, EMOM, Boxing, or Mobility.
- Purpose.
- Estimated duration.
- Key parameters.

Primary action:

- Open template details by tapping a card.

## Screen 2: Template Details

Purpose: review the workout before running it.

Main elements:

- Template title.
- Training type badge.
- Category badge.
- Purpose.
- Parameter summary grid.
- Exercise list.
- Equipment and notes.

Actions:

- Start.
- Edit.
- Duplicate.
- Rename.

## Screen 3: Template Editor

Purpose: adjust a template without making the form intimidating.

Main elements:

- Template name.
- Category selector.
- Training type selector.
- Main timing fields.
- Exercise list editor.
- Advanced fields grouped lower on the page.

Important UX rule:

Only show the common fields first. Training-specific fields can appear after the selected training type.

Timing and count fields should use stepper controls instead of plain inputs only. The value should still be readable and editable, but the primary interaction should be plus and minus buttons.

Recommended stepper increments:

| Field | Increment |
| --- | ---: |
| Work time | 5 sec |
| Rest time | 5 sec |
| Transition time | 5 sec |
| Warm-up | 30 sec |
| Cool-down | 30 sec |
| Rounds / sets | 1 |
| Blocks | 1 |
| Warning before end | 5 sec |
| Side change time | 5 sec |

## Screen 4: Active Timer

Purpose: guide the workout.

Main elements:

- Current phase.
- Current exercise.
- Huge countdown.
- Round/block progress.
- Next exercise preview.
- Progress bar.
- Pause/resume, skip, finish controls.

Phase colors:

- Warm-up / Prepare: blue.
- Work: green.
- Rest / Transition: amber.
- Complete: light neutral.

## Screen 5: Workout Complete

Purpose: finish clearly and let the user repeat or adjust.

Main elements:

- Completion message.
- Template name.
- Completed time.
- Rounds/blocks completed.
- Actions: Repeat, Edit template, Back to templates.

## Clickable Mockup

Open the static visual mockup:

```text
docs/gui_mockup.html
```

This mockup is not the final application. It is a visual reference for the Python GUI and later SwiftUI implementation.
