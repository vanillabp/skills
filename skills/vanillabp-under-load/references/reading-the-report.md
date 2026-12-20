# Reading the report

At the end of a run the simulator prints a report, and its URL shows the same text. The report
is a table with one row per stage, and a few sentences below it. The sentences already say which
queue turned first. Your job is to tell the user what that means for their application, and what
the run could not see.

The blueprint's `README.md` shows a real report under "Running it", and the table of queues and
settings under
[Which number to look at first](https://github.com/vanillabp-blueprints/module-under-load-springboot#which-number-to-look-at-first)
(Spring Boot) and
[the same section of the Quarkus twin](https://github.com/vanillabp-blueprints/module-under-load-quarkus#which-number-to-look-at-first).
Point the user there for the settings. Do not copy the table into your answer or into the
project. The wiki page
[The pools of an application](https://github.com/vanillabp/adapter-platform-integration/wiki/The-pools-of-an-application#reading-a-limit)
says the same from the side of the platform, with the meter names.

1. [The table](#the-table)<br>
   What each column is, and which ones to look at first.
1. [The outcomes and what to say](#the-outcomes-and-what-to-say)<br>
   One way to put each verdict to the user.
1. [What to tell the user every time](#what-to-tell-the-user-every-time)<br>
   The list of what the run did not measure, and the next step.

## The table

Each row is one stage: warm-up, steady, the steps, the peak and the drain. The columns fall into
two groups:

- **What was offered and what was done.** `offered/s` is the rate the driver asked for.
  `started/s` is the rate the application took. `delivered/s` is the rate of task deliveries.
  `customers` is the number of customers waiting in front of the application.
- **The queues.** The threads waiting for a database connection, the outbox and the age of its
  oldest entry, the execution slots in use, the share of time spent collecting garbage, and the
  live set. An execution slot exists only on Camunda 8. On other engines the column shows a dash.

A limit is a knee. From stage to stage the offered load rises. At some stage the work done stops
rising with it, while a queue keeps rising. The queue which started to rise first and kept rising
until the peak is the one which ran out. Read the rows from top to bottom and look for the first
stage where `started/s` or `delivered/s` falls behind `offered/s`.

## The outcomes and what to say

The report ends in one of these verdicts. Say the matching sentence first, in your own words, and
then show the report.

| The report says | What to tell the user |
|---|---|
| a queue turned first, and the work done stopped rising | This is the limit at this size. Name the queue and the setting the report names. Point to the table of the blueprint for what the setting means. |
| a queue turned first, but the work done still rose | A queue grew, but nothing ran out yet. The next size shows whether it becomes the limit. Do not tell them to change the setting yet. |
| the work done stopped rising, and no queue rose | The limit is somewhere the driver cannot see: the BPMS itself, or the persons of the load profile, who may be too few. Suggest more persons in the profile first, then the threads and slots in the wiki of the BPMS adapter. |
| nothing ran out at this size | Nothing ran out. Give the command for the next size. Do not call the application fast or ready for production. |
| the live set grew after the drain | This is a defect, not a setting. Something keeps objects it should let go. No setting fixes it. |
| `NOT FINISHED` | Workflows had not ended when the drain gave up. Read the table, not the verdict, and look at the queue which was still full. A run whose work never ends has not found a limit. It has hidden one. |
| requests or decisions failed | The log of the simulator says why. A failed call is part of the result, and it comes before any setting. |

Raise one setting at a time, and run again on the same machine. The next pool then turns at a
higher load. If the user changes two settings at once, the next run cannot tell which one helped.

## What to tell the user every time

Close every answer with these points. Leave out the ones which do not apply, and say why.

- **Handlers.** In a generated test application the handlers only record. The time of the real
  handlers, and of everything they call, is not in the numbers.
- **Side effects.** Handlers with side effects were not driven. Name the ports that were left out
  because they have no simulator.
- **Timers.** Name every timer which the run could not shorten, and the work behind it which never
  happened in the run.
- **The machine.** These are the numbers of one machine. Compare them only with runs of the same
  machine. They say which setting runs out first and roughly at which load. They do not promise a
  throughput in production.
- **The next step.** Give the URL of the next size, for example `?size=medium` after `small`, and
  say that it takes much longer. Ask the user to run it on a machine which does nothing else
  meanwhile. The skill does not run the larger sizes itself.

Do not invent numbers which the report does not show, such as a maximum number of users or of
workflows per day. If the user asks for one, explain that a run shows a knee on this machine, not
a capacity, and that the platform's own load run speaks in factors for the same reason. The
[weekly load run](https://github.com/vanillabp/adapter-platform-integration/blob/main/load-test/README.md#what-it-does-not-prove)
of the platform says what such a run does not prove.
