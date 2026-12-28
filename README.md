# team-schedule

Publishes upcoming Seahawks and Mariners games to
https://jeffskj.github.io/team-schedule/schedule.json every night.

Each game is `[start (Unix seconds), opponent, home game, time known, game ID]`.
Seahawks games also end with ESPN's ID for the opponent.
If the time isn't known, the start is 8 PM Eastern on game day.
