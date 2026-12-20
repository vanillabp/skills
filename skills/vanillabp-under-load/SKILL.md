---
name: vanillabp-under-load
description: Put a VanillaBP application or a BPMN model under load and find out which setting runs out first. Reads the BPMN, asks for what the model does not say (gateway shares, how long people think, how workflows arrive, how fast neighbour systems answer, the size of the aggregate, the hot path) and writes it into a load profile next to the BPMN. Then it generates a load project after the blueprint module-under-load, with a driver that plays customers, clerks and neighbour systems in a process of its own, runs it once at a small size, and reads the report. The report names the queue which turned first and its setting, such as the connection pool, the dispatch threads of the outbox, the worker threads of an adapter or the heap. Use whenever somebody asks how much load a VanillaBP application or workflow module takes, wants a load test, a load run or a capacity test, asks which pool or setting runs out first, or mentions a load profile.
license: Apache-2.0
compatibility: Written for VanillaBP 2.0.
metadata:
  author: vanillabp
  homepage: https://www.vanillabp.io
---

# Putting a VanillaBP application under load

Applications are tested for what they do. They are rarely tested for what happens when many
people use them at once. Then the first bad day in production is the first measurement.

A VanillaBP application has more places which can run out than an ordinary one. A start has two
phases and an outbox entry. The outbox entry is picked up and dispatched on another thread. A
delivery reads the workflow aggregate in a transaction of its own. The BPMS (business process
engine) brings its own threads on top. All of them share the connections of one pool. Under load
one of them runs out first, and it is a different one in every application.

This skill finds that one by measuring. You get three things:

1. a load profile: a YAML file next to the BPMN with what the model does not say about the load,
2. a load project you can run again: a driver which plays customers, clerks and neighbour
   systems, in a process of its own,
3. a first report from a small run, which names the setting that ran out first, or says that
   nothing ran out at this size.

The blueprint
[`module-under-load`](https://github.com/vanillabp-blueprints/blueprints/tree/main/blueprints-modules/module-under-load)
is the reference for all three. This skill applies it to the model and the application of the
user. It keeps no copy of the blueprint. Where the blueprint and this skill disagree, the
blueprint wins.

## Rules that hold in every step

- Never drive load against a system you did not start for this run. That means no production,
  no shared test environment and no real neighbour system. The driver plays the neighbour
  systems. Only the application under load and the simulator run, both on the machine of the
  user.
- Never drive a handler with a side effect in the real world, such as an email, a payment or a
  letter. Only a port whose adapter points at a simulator may be driven. If a port has no
  simulator, stop and say so. [references/load-project.md](references/load-project.md#side-effects-and-the-simulator-boundary)
  says what to do then.
- The driver runs in a process of its own, never in the JVM of the application. In the same JVM
  it takes CPU and heap from the application, and the report counts that as the application's.
- The driver plays behaviour, not a loop. A loop which starts workflows as fast as it can
  measures the loop.
- Ask for the load profile BEFORE you generate anything. Without it, the numbers describe a
  load nobody has.
- The run uses no load testing tool. A few hundred lines of Java in the simulator are enough,
  as the blueprint shows.
- Never assert a number of a run in a test. A test only proves that a tiny run starts and
  finishes.
- Run the load yourself once, at the smallest size, so the user sees numbers. Leave the larger
  sizes to the user. They take a long time and need a quiet machine.
- Compare runs of the same machine only. A machine shared with other work moves the same work
  by about half between two runs. That is more than most changes would.

## Before you start

Find out these five. Ask where the files do not answer them:

1. The BPMN model. Without a model there is nothing to drive. Ask for the file. Never invent a
   process.
2. The application, if there is one: the root folder of its Maven project.
3. The platform, Spring Boot or Quarkus. With an application, take the one it uses and never
   mix the two. Without an application, ask. If nobody can answer, take Spring Boot and say so.
4. The BPMS. With an application, take the one it uses. Without one, take Camunda 7: it is
   embedded, so the first run needs nothing else. Camunda 8 needs a running cluster. Never start
   one the user did not ask for.
5. Where the result goes. With an application, it goes into that project. Without one, it goes
   into a new folder `<process-id>-under-load` next to the BPMN, unless the user names another
   place.

## Procedure

### Step 1: read the blueprint

Fetch the entry `module-under-load` of the catalogue and the `AGENTS.md` it links for your
platform. Read both in their raw form:

- `https://raw.githubusercontent.com/vanillabp-blueprints/.github/main/blueprints.yaml`
- `https://raw.githubusercontent.com/vanillabp-blueprints/module-under-load-springboot/main/AGENTS.md`
  or `https://raw.githubusercontent.com/vanillabp-blueprints/module-under-load-quarkus/main/AGENTS.md`

Read the `README.md` of the same repository as well, at least the sections "The load profile",
"The driver plays behaviour, not a loop", "The driver is a process of its own" and "Which number
to look at first". Read the organisation-wide `AGENTS.md` the blueprint names. It holds the list
"Never do this", which holds here too.

If you cannot fetch these files, do not work from memory. Ask the user for the files or for
network access.

### Step 2: read the model

Walk through the BPMN from the start event and list:

- the tasks in their order, and which of them are service tasks and which user tasks,
- the message catch events and receive tasks, and which neighbour system sends each message,
- the timer events, with their durations or the expressions they read,
- the gateways, with the ids of their outgoing sequence flows,
- the boundary events, and where each one leads.

That list is the skeleton of the load. Every value of the load profile is keyed by the id of one
of these elements. [references/load-profile.md](references/load-profile.md#the-skeleton-of-the-load)
shows the table to write and what to look for in each element.

### Step 3: find the application and its simulators

Look at the project the user named. There are two cases:

- **The application has simulators.** A simulator is an application of its own. It stands in
  for a neighbour system and records what it was asked. This is the convention of the blueprint
  [`module-simulator`](https://github.com/vanillabp-blueprints/blueprints/tree/main/blueprints-modules/module-simulator).
  Then use the real application, and only add the driver to the simulator.
- **There is no application, or it has no simulators.** Then generate a test application from
  the model: a workflow module whose handlers only record what they got, with a simulator that
  plays every neighbour system.

[references/load-project.md](references/load-project.md#which-case-you-are-in) says how to tell the
two apart, and what to do with an application which has simulators for some of its ports but
not for all.

Tell the user which case you found before you go on. The second case measures less, and they
should know that from the start.

### Step 4: ask for the load profile and write it

No model holds these values. Ask the user, before you generate anything:

- how often each branch of a gateway is taken,
- how long a user task waits for a person, how many people work on it, and when people work,
- how workflows arrive: steady, a batch at midnight, or a spike after a mailing,
- how long each neighbour system takes to answer, and how often it does not answer at all,
- how big the workflow aggregate is, and which of its attributes reach the BPMS,
- which path is the hot path in production: the elements most workflows pass.

Ask all of them in one message, with the default you would take for each. Then write the answers
into `load-profile.yaml` next to the BPMN, with the defaults filled in where the user did not
answer. Mark each default with a comment, so the user sees what is a guess.

The file has the same keys as the load profile of the blueprint. So the blueprint's driver reads
it, and a filled-in example is in the blueprint. If a profile exists already, read it and ask
only for what is missing.

[references/load-profile.md](references/load-profile.md) has the questions with their defaults,
how each answer becomes a key, what to do with an answer that has no key, and a template of the
file.

### Step 5: generate the load project

Follow the twin of the blueprint for the platform you found before you started:

- With simulators, follow the section "Adding this blueprint to an existing project" of the
  blueprint's `AGENTS.md`, step by step. Keep the structure the project already has.
- Without simulators, generate the test application from the model on the structure of the
  blueprint, and replace its loan approval with the model of the user.

The driver walks through the same stages as the blueprint's driver: a warm-up, a steady stage at
the rate of the profile, steps of more load, a peak, and a drain. In the drain nobody arrives any
more, and the run waits until every workflow has ended and the outbox is empty.

[references/load-project.md](references/load-project.md) has the details for both cases: what the
driver plays, how timers are shortened, the meters the application has to publish, and the JMX
port.

### Step 6: build it and run it once

```bash
mvn install verify
```

Name every Maven profile the build needs with `-P`. The test which starts a tiny run has to pass.
It proves that the driver starts and finishes. Then run the smallest size once, as the
`README.md` of the blueprint says under "Running it": start the application, start the
simulator, start the run, and wait for the report. Stop both processes when the report is there.
Leave nothing running.

If the build or the run fails, read the message. A wrong key in the load profile stops the
simulator at startup, and the message names the key. A missing JMX port stops the run, and the
message names the options. Fix the cause. Never work around a message.

### Step 7: read the report and tell the user

A limit is a knee: the offered load keeps rising, the work done stops rising with it, and a
queue keeps rising. The queue which turned first names the setting to change. The blueprint's
`README.md` has the table of queues and settings, in the section "Which number to look at
first", for
[Spring Boot](https://github.com/vanillabp-blueprints/module-under-load-springboot#which-number-to-look-at-first)
and for
[Quarkus](https://github.com/vanillabp-blueprints/module-under-load-quarkus#which-number-to-look-at-first).
Point the user to that table. Do not copy it into the answer or into the project.

Tell the user, in this order:

1. the setting which ran out first and what to change, or that nothing ran out at this size,
2. the report as the run printed it,
3. what this run did not measure,
4. the command for the next size, and that they should run it on a quiet machine.

[references/reading-the-report.md](references/reading-the-report.md) explains the report, the
words to use for each outcome, and the list of what a run does not measure.

## What a run does not measure

Say this out loud every time. Do not leave it to the user to guess.

- A generated test application has handlers which only record. The time of the real handlers is
  missing, and so is everything they call.
- Handlers with side effects are never driven. Only the simulator convention marks that
  boundary. Where a port has no simulator, that part of the process is not in the numbers.
- A timer that the model writes as a literal duration cannot be shortened for the run. If it is
  longer than the run, the work behind it never happens in the run.
- The numbers of a laptop are not the numbers of production. A run tells which setting runs out
  first, and roughly at which load. It does not promise a throughput.

## Further reading

- [The pools of an application](https://github.com/vanillabp/adapter-platform-integration/wiki/The-pools-of-an-application):
  which pools a VanillaBP application has, what depends on what, and how to read a limit.
- [Observability](https://github.com/vanillabp/adapter-platform-integration/wiki/Observability):
  every meter VanillaBP publishes.
- [What VanillaBP is sized for](https://github.com/vanillabp/adapter-platform-integration/wiki/What-VanillaBP-is-sized-for):
  the load VanillaBP is built for.
- [Load measurement](https://github.com/vanillabp/adapter-platform-integration/wiki/Load-measurement)
  and the [weekly load run](https://github.com/vanillabp/adapter-platform-integration/blob/main/load-test/README.md)
  of the platform. They measure what VanillaBP itself costs, not your application. Read them for
  how the platform stages its work, why it compares medians of the same machine, and what it
  says it does not prove.
- The wiki of the [BPMS adapter](https://github.com/vanillabp/adapter-platform-integration/wiki/BPMS-adapters)
  you use, for the threads and slots of that engine.

To build the application itself, or to add a BPMN scenario to it, use the skill `vanillabp`.
