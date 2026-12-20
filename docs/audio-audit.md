# Windows audio and workflow audit

Tested on feature/obsidian-dark-bidi using temporary synthetic fixtures and the native Windows Qt platform. Baseline c2cdd6d. Run python -B -m scripts.audit_audio for the audible benchmark and python -B -m scripts.audit_buttons for the button sweep.

## Results

The first post-fix run submitted the first click at 9.852 ms versus 229.041 ms before. Cold means the first click with a newly created worker. The original test started the worker immediately before clicking. The fixed app starts it during interactive shell construction. Without that head start the intermediate build still needed 167.617 ms. Driver startup time varies.

Twenty clicks at alternating 80, 100, 125 and 150 ms intervals yielded 20 successful writes in each measured run. Median submission fell from 3.984 to 1.049 ms. The original sequence reset 13 unfinished buffers. The new 50 ms click includes a 10 ms fade. No unfinished rapid-click buffers were reset in the first post-fix run. Trailing generic clicks deliberately produce no write while semantic audio remains queued. All four original priority cutoffs were eliminated in the test.

The first list on each event row records the filename and GUI elapsed milliseconds through queue submission. The second list records milliseconds to waveOutWrite entry and the WinMM return code (zero indicates success). Times share one origin. Generic clicks and tab presses use QTest mouse events. Language uses combo selection. Other action timings begin at handler invocation, with delete confirmation bypassed. Individual actions are single observations. Shutdown includes window close and joining the worker from the benchmark. No system audio was recorded. The trace cannot establish physical speaker latency or exclude audible distortion.

## Functional scope

Each mode exercised 104 visible enabled Qt buttons across the eight base screens, 19 in Quick Schedule, Quest Preview, Confirmation and Track Detail, plus six sidebar buttons and the profile chip. The sweep counts calls before priority filtering, including muted requests. Across 520 interactions there were zero duplicate calls. This fixture does not enumerate every conditional state, keyboard shortcut, custom-painted target or failure path.

The native workflow test covers mixed-script normal and daily creation and edits, normal archive, restore and deletion, subtask splits and completion, daily completion and deactivation/reactivation, statistics, monthly rollover, queued medals after errors, saved preferences, both timeline directions and 40 unique persisted awards with idempotent reevaluation. Daily deletion is unavailable in the current service. Service calls, Qt handlers and simulated gestures are combined in this test.

Full offscreen discovery passed 334 tests in 74.748 seconds with no failures, errors or skips. Both architecture isolation tests passed.

## Baseline

~~~text
startup ms loads 1665.42 2
cold [('click.wav', 1.85)] [(229.041, 0)]
warm [('click.wav', 0.243)] [(2.122, 0)]
rapid [('click.wav', 0.203)] [(1.404, 0)]
rapid [('click.wav', 0.139)] [(8.609, 0)]
rapid [('click.wav', 0.135)] [(7.526, 0)]
rapid [('click.wav', 0.116)] [(2.034, 0)]
rapid [('click.wav', 0.198)] [(1.434, 0)]
rapid [('click.wav', 0.126)] [(11.187, 0)]
rapid [('click.wav', 0.168)] [(10.378, 0)]
rapid [('click.wav', 0.264)] [(4.889, 0)]
rapid [('click.wav', 0.111)] [(1.048, 0)]
rapid [('click.wav', 0.108)] [(4.063, 0)]
rapid [('click.wav', 0.118)] [(3.58, 0)]
rapid [('click.wav', 0.242)] [(1.492, 0)]
rapid [('click.wav', 0.124)] [(1.137, 0)]
rapid [('click.wav', 0.166)] [(7.423, 0)]
rapid [('click.wav', 0.169)] [(6.763, 0)]
rapid [('click.wav', 0.318)] [(2.245, 0)]
rapid [('click.wav', 0.153)] [(1.17, 0)]
rapid [('click.wav', 0.108)] [(10.357, 0)]
rapid [('click.wav', 0.109)] [(9.586, 0)]
rapid [('click.wav', 0.262)] [(3.905, 0)]
rapid resets during playback 13
tab [('click.wav', 0.25)] [(6.767, 0)]
subtask [('subtask_complete.wav', 21.548)] [(25.486, 0)]
complete [('quest_complete.wav', 16.136)] [(18.559, 0)]
archive [('delete.wav', 6.295)] [(6.743, 0)]
delete [('delete.wav', 6.318)] [(6.695, 0)]
theme [('click.wav', 34.873)] [(35.327, 0)]
language [] []
error [('error.wav', 0.05)] [(1.832, 0)]
trailing [('click.wav', 0.24)] [(5.488, 0)]
error cutoffs 1
quest_complete [('quest_complete.wav', 0.216)] [(0.827, 0)]
trailing [('click.wav', 0.476)] [(13.838, 0)]
quest_complete cutoffs 1
level_up [('levelup.wav', 0.054)] [(0.919, 0)]
trailing [('click.wav', 0.129)] [(2.847, 0)]
level_up cutoffs 1
achievement_unlock [('new_achievement_gain.wav', 0.037)] [(0.549, 0)]
trailing [('click.wav', 0.124)] [(2.079, 0)]
achievement_unlock cutoffs 1
muted [] []
enable [('subtask_complete.wav', 8.718)] [(9.78, 0)]
shutdown ms 39.009 alive False
~~~

## After fixes

~~~text
startup ms loads 1145.81 2
cold [('click.wav', 2.428)] [(9.852, 0)]
warm [('click.wav', 0.22)] [(1.726, 0)]
rapid [('click.wav', 0.149)] [(1.132, 0)]
rapid [('click.wav', 0.208)] [(2.413, 0)]
rapid [('click.wav', 0.211)] [(4.227, 0)]
rapid [('click.wav', 0.119)] [(1.037, 0)]
rapid [('click.wav', 0.122)] [(0.982, 0)]
rapid [('click.wav', 0.114)] [(0.86, 0)]
rapid [('click.wav', 0.106)] [(0.945, 0)]
rapid [('click.wav', 0.174)] [(1.591, 0)]
rapid [('click.wav', 0.172)] [(1.275, 0)]
rapid [('click.wav', 0.173)] [(0.816, 0)]
rapid [('click.wav', 0.16)] [(1.674, 0)]
rapid [('click.wav', 0.33)] [(1.583, 0)]
rapid [('click.wav', 0.11)] [(0.841, 0)]
rapid [('click.wav', 0.122)] [(1.069, 0)]
rapid [('click.wav', 0.122)] [(0.893, 0)]
rapid [('click.wav', 0.124)] [(0.95, 0)]
rapid [('click.wav', 0.118)] [(1.368, 0)]
rapid [('click.wav', 0.127)] [(1.061, 0)]
rapid [('click.wav', 0.121)] [(1.012, 0)]
rapid [('click.wav', 0.145)] [(0.945, 0)]
rapid resets during playback 0
tab [('click.wav', 0.157)] [(1.705, 0)]
subtask [('subtask_complete.wav', 12.67)] [(16.129, 0)]
complete [('quest_complete.wav', 13.804)] [(19.695, 0)]
archive [('delete.wav', 7.214)] [(12.694, 0)]
delete [('delete.wav', 7.062)] [(7.343, 0)]
theme [('click.wav', 23.855)] [(24.731, 0)]
language [('click.wav', 9.066)] [(15.959, 0)]
error [('error.wav', 0.027)] [(2.375, 0)]
trailing [('click.wav', 0.14)] []
error cutoffs 0
quest_complete [('quest_complete.wav', 0.04)] [(0.376, 0)]
trailing [('click.wav', 0.143)] []
quest_complete cutoffs 0
level_up [('levelup.wav', 0.035)] [(4.691, 0)]
trailing [('click.wav', 0.265)] []
level_up cutoffs 0
achievement_unlock [('new_achievement_gain.wav', 0.033)] [(5.87, 0)]
trailing [('click.wav', 0.131)] []
achievement_unlock cutoffs 0
muted [] []
enable [('subtask_complete.wav', 5.215)] [(6.57, 0)]
shutdown ms 26.295 alive False
~~~

## Repeat verification

~~~text
startup ms loads 1000.99 2
cold [('click.wav', 0.895)] [(2.623, 0)]
warm [('click.wav', 0.081)] [(0.788, 0)]
rapid [('click.wav', 0.132)] [(0.799, 0)]
rapid [('click.wav', 0.126)] [(0.96, 0)]
rapid [('click.wav', 0.108)] [(0.91, 0)]
rapid [('click.wav', 0.281)] [(1.592, 0)]
rapid [('click.wav', 0.16)] [(2.511, 0)]
rapid [('click.wav', 0.114)] [(0.933, 0)]
rapid [('click.wav', 0.158)] [(1.519, 0)]
rapid [('click.wav', 0.242)] [(1.273, 0)]
rapid [('click.wav', 0.118)] [(1.029, 0)]
rapid [('click.wav', 0.121)] [(0.895, 0)]
rapid [('click.wav', 0.129)] [(0.957, 0)]
rapid [('click.wav', 0.116)] [(1.126, 0)]
rapid [('click.wav', 0.157)] [(0.879, 0)]
rapid [('click.wav', 0.131)] [(1.091, 0)]
rapid [('click.wav', 0.132)] [(1.037, 0)]
rapid [('click.wav', 0.128)] [(0.99, 0)]
rapid [('click.wav', 0.147)] [(1.46, 0)]
rapid [('click.wav', 0.201)] [(1.976, 0)]
rapid [('click.wav', 0.163)] [(1.346, 0)]
rapid [('click.wav', 0.13)] [(1.113, 0)]
rapid resets during playback 0
tab [('click.wav', 0.268)] [(1.294, 0)]
subtask [('subtask_complete.wav', 16.659)] [(21.774, 0)]
complete [('quest_complete.wav', 13.415)] [(18.577, 0)]
archive [('delete.wav', 6.2)] [(11.784, 0)]
delete [('delete.wav', 6.636)] [(6.944, 0)]
theme [('click.wav', 23.903)] [(24.129, 0)]
language [('click.wav', 6.662)] [(9.658, 0)]
error [('error.wav', 0.033)] [(3.934, 0)]
trailing [('click.wav', 0.13)] []
error cutoffs 0
quest_complete [('quest_complete.wav', 1.418)] [(1.78, 0)]
trailing [('click.wav', 0.15)] []
quest_complete cutoffs 0
level_up [('levelup.wav', 0.04)] [(3.653, 0)]
trailing [('click.wav', 0.421)] []
level_up cutoffs 0
achievement_unlock [('new_achievement_gain.wav', 0.038)] [(6.669, 0)]
trailing [('click.wav', 0.253)] []
achievement_unlock cutoffs 0
muted [] []
enable [('subtask_complete.wav', 5.554)] [(6.536, 0)]
shutdown ms 25.532 alive False
~~~
