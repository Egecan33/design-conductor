---
name: chart-design
description: Use when building or reviewing a chart, graph, sparkline, stat tile or dashboard metric in any library (Recharts, D3, Chart.js, ECharts, matplotlib, plain SVG), or when a chart is hard to read - too many colours, a legend far from the lines, heavy gridlines, a truncated axis, series that look alike.
---

# Chart design

A chart answers one question. Decide the question, pick the form that answers it, then remove everything that does not help the answer be read. The three upstream packs stop at "do not animate charts"; this skill covers the rest.

## Form follows the question

| Question | Form |
|---|---|
| How does it change over time | Line. Bars only when each period is a separate total |
| Which is biggest | Horizontal bars, sorted by value |
| What share of a whole | One stacked bar, or bars. Pie only for two or three parts |
| How are two measures related | Scatter |
| How is it distributed | Histogram or box plot |
| One number and its direction | Stat tile: the number, the unit, the change against a named period |

One chart, one question. Two questions are two charts side by side, sharing an axis where they can.

## Colour

- Categorical: at most 6 series. Beyond that, highlight the one or two that matter and draw the rest in one grey, or use small multiples.
- Build the palette in OKLCH: spread hues, hold lightness within a band of 0.15 so no series shouts, and keep each at 3:1 against the background.
- Check that every pair stays apart under deuteranopia and protanopia, and give lines a second code: direct labels, end markers or dash patterns.
- Order has meaning: sequential data uses one hue from light to dark; data with a midpoint uses two hues meeting at a neutral.
- A colour keeps its series across every chart on the page. The same product is the same colour everywhere.
- Red and green are reserved for bad and good. Do not spend them on categories.

## Labels

- Label lines at their right end, in the line's colour. A legend is the fallback when labels would collide, and then it sits above the plot in the order the series appear.
- The title states the finding or the measure with its unit ("Win rate by deck, last 30 days, %"). The y-axis then needs no rotated title.
- Numbers use tabular digits, the fewest decimals that distinguish values, and a unit once (in the title or the top tick).
- Dates: the fewest ticks that orient (weeks or months), never one per data point.
- Text in a chart is 12px or more and passes 4.5:1.

## Axes and grid

- Bars start at zero. Always.
- Lines may use a tight domain when the change is the point; then the axis shows its start value plainly and never looks like zero.
- Horizontal gridlines only, 3–5 of them, hairline, one step off the background. No box around the plot, no tick marks where a gridline already is.
- A reference line (target, average, 50%) is labelled on the line and drawn dashed.
- Two y-axes on one chart mislead; use two charts.

## Marks

- Line weight 1.5–2px; the highlighted series 2.5px. Points only at values worth reading (the last, the peak) or when there are fewer than about 12.
- Bar gap is about half a bar width. Radius of 2px on the free end at most.
- No 3D, no gradient fills under more than one line, no shadows on marks.

## Interaction and motion

- Hover or tap shows the exact values for that x position for all series at once, sorted as they stack on screen. It appears with no delay and no transition.
- On touch, the whole plot is the target; the nearest x snaps.
- Data does not animate on update, sort or filter (ruling R06). A single draw-in of 300ms or less on first load is the ceiling, and it is off under reduced motion.
- Loading keeps the axes and plot size so nothing shifts when data arrives. Empty says what would appear and how to get it.

## Stat tiles

- Order: label, number, change. The number is the largest thing; the label is plain text, not tracked capitals.
- A change always names its baseline ("+4.2 pts vs last week") and carries an arrow or sign as well as colour.
- A sparkline in a tile has no axes and ends in a dot at the current value.

## Check

1. Cover the title. Does the chart still say what it measures and in what unit?
2. View in greyscale. Can each series still be told apart or read from its label?
3. Does anything on the chart not help answer the question? Remove it.
