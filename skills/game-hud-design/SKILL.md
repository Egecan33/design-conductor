---
name: game-hud-design
description: Use when designing or reviewing in-game UI - a HUD, health or mana bars, a hand of cards, turn timers, damage numbers, cooldowns, pause and results screens - on web, mobile or desktop, or when a game overlay hides the play field, misses taps or is unreadable mid-action.
---

# Game HUD design

A HUD is read in a glance while the player's attention is on the play field. Web design rules assume a reader; a HUD has a player. Every rule here follows from that: the play field wins, a glance must be enough, and feedback follows the game's clock.

## Glance budget

| Element | Rule |
|---|---|
| Play field | At least 70% of the screen stays clear during play. The centre third carries no fixed HUD |
| Vital values (health, timer, the one resource that decides this turn) | Readable in under half a second: one number, one bar, never a sentence |
| Count of fixed HUD groups | Five or fewer on a phone, seven on desktop. More goes behind a hold or a pause |
| Placement | Same corner for the whole game. A value that moves is a value that gets misread |
| Own side vs opponent | Own values near the thumb or bottom edge, opponent's mirrored at the top |

## Size and reach

- Touch targets 48px with 8px between them during play; a missed tap costs a turn, not a moment. 64px for the action taken most.
- Phone, one-handed portrait: primary actions in the bottom 40%. Landscape: actions under the two thumbs, information in the top centre.
- Keep all HUD inside the safe area (`env(safe-area-inset-*)`) plus 8px. Notches and home bars hide corners.
- HUD numbers: 18px or more on a phone, 24px or more on a TV or handheld at arm's length. Tabular digits, so a changing value does not shake.
- Cards in hand: the cost and the name stay visible when cards overlap. Fan from the bottom edge; lift the touched card 12–20% of its height and scale it to at least 1.5× for reading.

## Colour and state

- Text and digits over the play field get their own backing: a solid plate or a 2px dark outline. Contrast is measured against the busiest frame, not an empty board.
- One colour, one meaning, for the whole game: health, resource, damage, heal, warning. A decorative use of the damage colour is a bug.
- Never colour alone. Pair with shape, icon, position or a number, and check the palette under deuteranopia and protanopia. Red versus green for own and enemy is the classic failure; use blue versus orange or add a shape.
- Disabled is not hidden. An unaffordable card stays in place, dimmed to 50–60%, with the missing cost shown.

## Feedback timing

Feedback runs on the game's clock, so durations are longer than the interface values in `rulings.md` where the player needs to read a result, and shorter where they need to act.

| Event | Timing |
|---|---|
| Input acknowledged (card picked, button pressed) | Within 100ms, always, even if the server has not answered |
| Bar change | Value jumps at once; a ghost segment behind it drains over 400–600ms so the size of the hit is visible |
| Damage or heal number | In over 80–120ms, readable 500–700ms, out over 150–200ms. Rises 24–40px. Critical: 1.3–1.5× size, never a longer stay |
| Many numbers at once | Offset each by 40–60ms and 8–12px sideways; above five, merge into one total |
| Turn change | Banner 600–900ms total, skippable by any input, never blocks the first action |
| Screen shake | 4–8px, 150–250ms, decaying. Off under reduced motion and behind a setting |

## Timers

- Show time as a draining shape plus digits for the last 10 seconds.
- Warn in three steps: colour change at 33% left, digits at 10s, a pulse at 5s of at most 1Hz and 6% scale, with a sound or haptic tick. Never flash faster than 3 times a second.
- The timer never covers the thing the player must act on.

## Never animate

- The digits of health, mana or score ticking through intermediate values. Swap the number; animate the bar.
- Hand re-layout on every hover. Move only the touched card and its neighbours.
- Anything that delays the next legal input. If an animation must finish first, it is 300ms or less or skippable.

## Menus, pause, results

- Pause is reachable in one tap and stops the game clock, timers and sound together.
- Results state the outcome first, in one word, then the two or three numbers that explain it, then one primary action (play again). Rewards count up once, 600–1000ms, skippable.
- Settings carry: reduced motion, shake off, colour-blind palette, text size, left-handed layout.

## Check before shipping

1. Screenshot the busiest moment of a match. Can a stranger read health, resource and timer in one second?
2. Play one-handed on the smallest supported phone. Any missed taps?
3. Turn on the colour-blind filter and reduced motion. Is every state still distinguishable?
4. `python3 ../design-conductor/scripts/rulings_lint.py <path> --surface product` for the shared floor (zoom lock, reduced motion, text size).
