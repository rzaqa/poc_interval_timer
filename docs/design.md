# Rail's Fitness Timer: Prototype Design

## Product Goal

Rail's Fitness Timer is a no-ads interval training timer for trainers and athletes who need to create, duplicate, rename, edit, and run workout templates.

The prototype should answer one main question: does the template-based workflow feel simple enough for daily use while still supporting different training styles?

## First Prototype Scope

The first version will support six training types:

1. HIIT
2. Circuit Training
3. Tabata
4. EMOM
5. Boxing / Kickboxing Rounds
6. Mobility / Stretching

The app should be built around templates, not isolated timer modes. Every training type starts as a default template that the user can duplicate, rename, edit, and run.

## Core UX Flow

The primary flow should be:

```text
Choose template -> Review details -> Edit if needed -> Start workout -> Finish summary
```

The app should avoid hidden features. Main actions should be visible:

- Start
- Edit
- Duplicate
- Rename
- Delete
- Pause
- Resume
- Skip
- Finish

## Main Screens

### Templates Screen

Purpose: choose what kind of workout to run.

Content:

- List of default training templates.
- List of duplicated or custom user templates.
- Search or filter can come later.

Each template card should show:

- Training name.
- Training type.
- Main purpose.
- Estimated duration.
- Key parameters, such as rounds, work time, and rest time.

### Template Details Screen

Purpose: understand and adjust the workout before starting.

Content:

- Template name.
- Training type.
- Main purpose.
- Exercise list.
- Timer parameters.
- Equipment.
- Coaching notes.

Actions:

- Start workout.
- Edit template.
- Duplicate template.
- Rename template.

### Template Editor Screen

Purpose: create or change a reusable workout.

Fields:

- Training name.
- Training type.
- Warm-up time.
- Preparation time.
- Exercise names.
- Work time.
- Rest between exercises.
- Number of rounds or sets.
- Rest between rounds or sets.
- Number of blocks.
- Rest between blocks.
- Side change time.
- Cool-down time.
- Sound signals.
- Intensity target.
- Equipment.
- Notes or coaching cues.

The editor should show only the fields relevant to the selected training type by default. Advanced fields can be grouped, but they should not be hidden behind unclear controls.

### Active Timer Screen

Purpose: guide the user through the workout.

Content:

- Current phase: Warm-up, Prepare, Work, Rest, Transition, Round Rest, Cool-down, Complete.
- Current exercise name.
- Large countdown timer.
- Current round, block, or interval.
- Next exercise preview.
- Progress indicator.

Controls:

- Pause / Resume.
- Skip phase.
- Finish workout.

The screen should be readable at arm's length and easy to use while tired.

### Workout Complete Screen

Purpose: confirm completion and support repetition.

Content:

- Template name.
- Completed duration.
- Completed rounds or blocks.
- Simple completion status.

Actions:

- Repeat workout.
- Edit template.
- Back to templates.

## Default Templates

### 1. HIIT

Purpose: high-intensity cardio, fat loss, conditioning, and power endurance.

Default parameters:

- Warm-up: 5 min.
- Exercises: 5.
- Work time: 40 sec.
- Rest between exercises: 20 sec.
- Rounds: 4.
- Rest between rounds: 90 sec.
- Cool-down: 5 min.
- Intensity target: hard.

Example exercises:

- Jump squats.
- Push-ups.
- Burpees.
- Mountain climbers.
- High knees.

### 2. Circuit Training

Purpose: full-body conditioning, strength endurance, and group training.

Default parameters:

- Warm-up: 5 min.
- Exercises: 6.
- Work time per station: 40 sec.
- Transition time: 20 sec.
- Circuits: 4.
- Rest between circuits: 90 sec.
- Cool-down: 5 min.
- Equipment: dumbbells, mat.

Example exercises:

- Squats.
- Push-ups.
- Lunges.
- Plank.
- Dumbbell rows.
- Mountain climbers.

### 3. Tabata

Purpose: very short and very intense conditioning.

Default parameters:

- Warm-up: 5 min.
- Work time: 20 sec.
- Rest time: 10 sec.
- Rounds per block: 8.
- Blocks: 1.
- Rest between blocks: 60 sec.
- Cool-down: 3 min.
- Intensity target: max effort.

Example exercises:

- Air squats.
- Push-ups.
- Bike sprint.
- Battle ropes.

### 4. EMOM

Purpose: strength, conditioning, pacing, and work capacity.

Default parameters:

- Warm-up: 5 min.
- Total duration: 12 min.
- Interval length: 60 sec.
- Exercises: 3.
- Reps per exercise: configurable.
- Rest: remaining time in each minute.
- Cool-down: 3 min.
- Intensity target: moderate to hard.

Example exercises:

- Minute 1: 12 kettlebell swings.
- Minute 2: 10 push-ups.
- Minute 3: 12 goblet squats.

### 5. Boxing / Kickboxing Rounds

Purpose: fight conditioning, skill practice, and cardio endurance.

Default parameters:

- Warm-up: 5 min.
- Round duration: 3 min.
- Rest between rounds: 60 sec.
- Rounds: 6.
- Warning signal before round end: 10 sec.
- Cool-down: 5 min.
- Intensity target: moderate to hard.

Example round focus:

- Jab and cross.
- Footwork.
- Defense.
- Kicks.
- Combinations.
- Freestyle.

### 6. Mobility / Stretching

Purpose: joint range of motion, movement quality, flexibility, and recovery.

Default parameters:

- Preparation time: 30 sec.
- Hold time: 45 sec.
- Side duration: 45 sec.
- Transition time: 15 sec.
- Positions: 6.
- Rounds: 1.
- Breathing time: included in holds.
- Total session time: flexible.
- Intensity target: easy.

Example positions:

- Hip flexor stretch.
- Hamstring stretch.
- Thoracic rotation.
- Child's pose.
- Couch stretch.
- Deep squat hold.

## Shared Template Fields

All templates should support:

- Template id.
- Training name.
- Training type.
- Main purpose.
- Exercises.
- Warm-up time.
- Preparation time.
- Work time.
- Rest time.
- Transition time.
- Rounds or sets.
- Blocks.
- Rest between rounds.
- Rest between blocks.
- Cool-down time.
- Side change time.
- Sound signals.
- Equipment.
- Intensity target.
- Notes.

## Prototype Decisions

- The first Python GUI should use a simple mobile-sized window.
- The template list should be the first screen.
- The active timer should use large typography.
- The first version should store templates in memory or a simple local JSON file.
- The app should not include authentication, payments, ads, social features, or analytics.

## Later iOS Direction

When moving from Python prototype to iOS:

- Rebuild the UI in SwiftUI.
- Keep the template model concept.
- Convert timer behavior into a testable state machine.
- Add sound and haptic cues.
- Add saved custom templates.
- Add background/lock-screen behavior if required.
- Add accessibility support from the beginning.
