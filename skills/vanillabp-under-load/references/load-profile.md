# The load profile

The load profile holds what the BPMN model does not say about the load it gets. It is a YAML file
called `load-profile.yaml`, next to the BPMN files. Every value is keyed by the id of the BPMN
element it is about, so the profile stays next to the model it describes.

The file has the same keys as the profile of the blueprint `module-under-load`. The blueprint
ships a filled-in example in
`loan-approval/src/main/resources/loan-approval/load-profile.yaml`, and its section
[The load profile](https://github.com/vanillabp-blueprints/module-under-load-springboot#the-load-profile)
explains it. Read that file before you write one. If it has keys this page does not name, the
blueprint is right and this page is out of date.

1. [The skeleton of the load](#the-skeleton-of-the-load)<br>
   The table you write from the model before you ask anything.
1. [The questions and their defaults](#the-questions-and-their-defaults)<br>
   What to ask, and what to take when nobody knows.
1. [Answers without a key](#answers-without-a-key)<br>
   Working hours, batches and spikes, and the attributes which reach the BPMS.
1. [Where the file goes](#where-the-file-goes)<br>
   Next to the BPMN, in the application or in the generated project.
1. [A template](#a-template)<br>
   The shape of the file, with the defaults marked.

## The skeleton of the load

Before you ask the user anything, write this table from the model. Show it to the user together
with the questions. It tells them which ids the answers belong to.

| Element id | Type | What the load needs to know |
|---|---|---|
| a start event | start | how workflows arrive |
| a service task | service task | nothing, unless it calls a neighbour system and waits for the answer |
| a user task | user task | how many people work on it, and how long one holds a task |
| a message catch event or receive task | message | which neighbour system answers, how late, and how often never |
| a timer event | timer | its duration or the expression it reads, and whether the run can shorten it |
| an exclusive or inclusive gateway | gateway | the share of each outgoing sequence flow, by the id of the flow |
| an event-based gateway | gateway | nothing: the events behind it decide, so ask about those |
| a boundary event | boundary | where it leads, and what makes it happen under load |

Write the elements in the order a workflow meets them on its most likely path. A sequence flow
without an id cannot get a share. If a gateway has such a flow, say so and ask the user to give
the flow an id in the model.

## The questions and their defaults

Ask all questions in one message. Give the default next to each one, so the user only has to
answer where the default is wrong. These defaults are the values of the blueprint's profile. They
are sized so that a laptop shows a result in a few minutes.

| Question | Key | Default |
|---|---|---|
| How often is each branch of a gateway taken? | `gateways.<gateway-id>.<flow-id>` | equal shares. The shares of one gateway add up to 1 |
| How many people work on a user task at the same time? | `people.<user-task-id>.persons` | `24` |
| How long does a person hold the task while thinking? | `people.<user-task-id>.think-time` | `PT2S` |
| How far is one think time off the average? | `people.<user-task-id>.think-time-spread` | `PT1S` |
| How do workflows arrive? | `arrivals.pattern` | `random` |
| How many workflows start per second on a normal day? | `arrivals.per-second` | `4` |
| What is the name of each neighbour system? | `neighbours.<element-id>.name` | the name of the message or of the task |
| How long does it take to answer? | `neighbours.<element-id>.latency` | `PT0.3S` |
| How far is one answer off the average? | `neighbours.<element-id>.latency-spread` | `PT0.2S` |
| How often does it never answer? | `neighbours.<element-id>.no-answer-share` | `0.05` |
| How big is the aggregate, in bytes? | `aggregate.size-bytes` | `2048` |
| Which elements do most workflows pass? | `hot-path` | the path through the largest share of each gateway |

The file also names the BPMN process id in `process` and the format in `version`, which is `1`
today.

Some answers need a word of care:

- **Think time.** A real person thinks for minutes. A run that lasts minutes cannot wait that
  long. So the profile shortens the think time, and gives enough persons that they do not become
  the limit themselves. Write the real think time into a comment next to the value.
- **Arrivals.** `random` gives gaps which vary like real arrivals do: many short ones, a few long
  ones. `even` gives the same gap every time. Take `random` unless the workflows really come from
  a clock.
- **Neighbour systems.** Key a neighbour by the element which waits for its answer: the message
  catch event or receive task for an answer that comes later, the service task for a call that
  answers at once. Keep the latency well below the timer which gives up waiting, if the model has
  one. Otherwise every answer comes too late.
- **The gateway default.** If nobody knows the shares, take equal shares and say so. Never guess
  that the expensive branch is rare.
- **The hot path.** It is in the report, so whoever reads the numbers knows which path produced
  them. If the user names a path the shares do not make the most likely one, ask which of the two
  is right.

## Answers without a key

Version 1 of the profile has no key for some of the answers. The driver stops at a key it does not
know, so never invent one. Write these answers as comments at the top of the file, under a
heading `Answers without a key`. Then use them where they fit:

- **When people work.** Count the persons who work at the same time in the busiest hour. That
  number goes into `persons`.
- **A batch at midnight or a spike after a mailing.** This says how high the peak of the run has
  to reach. The blueprint's driver offers `per-second` in the steady stage, a quarter more in each
  step, and in the peak two steps more than the last step. So the peak offers
  `per-second × (1 + 0.25 × (steps + 2))`. Pick the run size whose peak reaches the rate of the
  spike, or add a size with more steps to the configuration of the simulator. Keep `per-second` at
  the rate of a normal day.
- **A timer which wakes many workflows at once.** This is the batch the model already has. The
  blueprint's payout run shows it: every workflow gets the same due date, so they all wake up in
  the same moment. Write down how many workflows wait in such a timer on a normal day.
- **The attributes which reach the BPMS.** Write their names and rough sizes. In a generated test
  application the aggregate carries the same attributes, so the BPMS gets values of the same size.
  In a real application they are already there.

If the user needs one of these as a real key, that is a change of the profile format. It belongs
in the blueprint first. The skill follows afterwards.

## Where the file goes

The profile lives next to the BPMN files of the workflow module:

- In an application, put it at `<module>/src/main/resources/<module-id>/load-profile.yaml`, as the
  blueprint does. The build of the simulator copies it in, so there is only one file to change.
- In a generated test application, the BPMN of the user is copied into the workflow module of
  that project, and the profile goes next to it in the same way.
- If the user only gave a BPMN file, write a copy of the profile next to that file as well, and
  tell the user which one the build reads.

If a profile exists already, read it first. Keep every value the user wrote. Ask only for the
keys that are missing, and for elements of the model the profile does not name yet. Tell the user
about keys whose element is no longer in the model.

## A template

Replace the ids with the ids of the model. Mark every default with `# default`. Every section
has to be there. If the model has no gateway, no user task or no neighbour system, write the
section as `gateways: {}`, `people: {}` or `neighbours: {}`. The blueprint's driver stops at a
missing section.

```yaml
# The load profile of the workflow module '<module-id>': what the BPMN model does not say about
# the load it gets. Every key below a section names a BPMN element by its id.
#
# Answers without a key:
# - people work from 8:00 to 17:00, about 40 at the same time in the busiest hour
# - a mailing on the first Monday of the month brings about 30 starts per second for an hour
version: 1
process: <process-id>
hot-path:
  - <element-id>
  - <element-id>
arrivals:
  pattern: random
  per-second: 4
aggregate:
  size-bytes: 2048 # default
gateways:
  <gateway-id>:
    <flow-id>: 0.8
    <flow-id>: 0.2
people:
  <user-task-id>:
    persons: 40
    think-time: PT2S # shortened, a real assessment takes about ten minutes
    think-time-spread: PT1S # default
neighbours:
  <element-id>:
    name: <system name>
    latency: PT0.3S # default
    latency-spread: PT0.2S # default
    no-answer-share: 0.05 # default
```
