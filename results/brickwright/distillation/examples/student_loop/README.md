# Student example — repeated explore calls

The [excerpt](excerpt.json) shows turns 12–14 of test case `sample-0484` with seed 42 and the final adapter. It includes the latest tool feedback before each request, the visible response and the call arguments. Earlier history and the long system prompt are omitted.

The call IDs differ, but the normalized `explore` calls contain identical code. On turn 14, the driver recorded the same action for the third consecutive turn and stopped before executing it. The rule compares actions and arguments regardless of response length.

See [all ten test runs](../../results/final_test.csv) for the distribution of stop reasons.
