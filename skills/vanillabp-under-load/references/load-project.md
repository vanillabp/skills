# The load project

The load project is what the user keeps: the driver, the simulator it runs in, the configuration
of the run, and a test which proves that a tiny run starts and finishes. Its reference is the
blueprint `module-under-load`, in the twin of the platform the application uses. Read the
`AGENTS.md` and the `README.md` of that twin first. This page only adds what the blueprint cannot
know: which case you are in, and how the model of the user becomes the load.

1. [Which case you are in](#which-case-you-are-in)<br>
   An application with simulators, or a test application generated from the model.
1. [Side effects and the simulator boundary](#side-effects-and-the-simulator-boundary)<br>
   Which ports may be driven, and what to do with a port that has no simulator.
1. [An application with simulators](#an-application-with-simulators)<br>
   Add the driver to the simulator, and change the application as little as possible.
1. [A test application from the model](#a-test-application-from-the-model)<br>
   A workflow module whose handlers only record.
1. [What both cases need](#what-both-cases-need)<br>
   Stages, timers, meters, the JMX port, the database and the test.

## Which case you are in

An application has simulators when it follows the blueprint
[`module-simulator`](https://github.com/vanillabp-blueprints/blueprints/tree/main/blueprints-modules/module-simulator).
Look for these signs:

- a Maven module, usually `simulator`, which is an application of its own and is never a
  dependency of the application,
- a port per neighbour system: an interface in the workflow module, named after the role of the
  system, such as `CreditBureau`,
- a module `<name>-api` per neighbour system, with a `client` and a `server` submodule. The adapter
  of the port uses the `client`, and the simulator implements the `server`,
- a configuration which points the adapters at the simulator, for example a Spring profile or a
  set of `base-url` values.

Then list every port the handlers of the workflow module call, and check for each one that the
simulator plays it. Three outcomes are possible:

| What you find | The case |
|---|---|
| every port has a simulator | the real application, with the driver added to the simulator |
| there is no application, or no port has a simulator | a test application generated from the model |
| some ports have a simulator, some do not | read the next section before you go on |

## Side effects and the simulator boundary

A handler which sends an email, books a payment or prints a letter must not run a thousand times.
The only thing which marks that boundary is the simulator convention. A port whose adapter points
at a simulator is safe to drive. A port which talks to a real system is not.

If a port has no simulator, never drive the application as it is. Do not replace the port with a
stand-in bean inside the application either. Then the application under load is not the one which
runs in production, and the driver would sit in its JVM. Offer the user two ways instead, and let
them choose:

1. Give the port a simulator first, the way `module-simulator` shows: a `<name>-api` module with
   `client` and `server`, a REST adapter for the port, and the simulator side. This changes the
   application. It is the better way, because the same simulator then serves the integration tests
   as well. To build it, use the skill `vanillabp`.
2. Generate a test application from the model, as described below. Then the real handlers are not
   measured at all. Say so in the report.

If the user chooses neither, stop. Write down which port blocks the run.

## An application with simulators

Follow the section "Adding this blueprint to an existing project" of the blueprint's `AGENTS.md`,
step by step. These points come up in nearly every project:

- **The simulator exists already.** Add the driver to it: the package with the load run, its
  configuration and its two URLs. Do not copy a second simulator next to it. The simulator keeps
  playing the neighbour systems as before. Its controllers take the latency and the share of
  missing answers from the load profile.
- **The API of the module.** Customers and clerks call the API of the workflow module with its
  generated client, as a browser or a task list would. If the API has no module `<name>-api` with
  `client` and `server`, give it one, as step 3 of the blueprint says.
- **A user task without an API.** Clerks need a task list and a way to complete a task. If the
  module offers neither, the driver cannot play people. Stop and ask the user. Never complete a
  user task through the BPMS directly. A real clerk cannot do that either.
- **What the application gets.** Only what an operator has as well: the actuator with the
  Prometheus format, and a JMX port for a run. Nothing in the workflow module is made for the
  driver.

## A test application from the model

Without simulators, generate a small application which runs the model of the user. Take the twin
of the blueprint for the platform as the base. Replace its placeholders as its `AGENTS.md` lists,
and replace its loan approval with the model of the user:

- **The model.** Copy the BPMN into `<module-id>/processes/<adapter-id>/`. A model from a business
  analyst often lacks engine attributes. Add them in the copy, as step 2 of the skill `vanillabp`
  and the table of your BPMS adapter's wiki say. Never change the file the user gave you.
- **Service tasks.** One `@WorkflowTask` method per service task. It only records: it writes into
  the aggregate that it ran, and returns. A service task which calls a neighbour system calls a
  port instead, whose REST adapter calls the simulator.
- **User tasks.** The aggregate holds the open task id, as in the blueprint. The API of the module
  offers the open tasks as a task list, and a URL which completes a task. Clerks in the driver use
  both.
- **Messages.** The simulator plays the neighbour system which sends the message. It calls a
  callback of the application after the latency of the profile, or never. The callback correlates
  the message.
- **Gateways.** The condition reads a field of the aggregate. Whoever decides in real life sets it:
  the clerk who completes a user task, or the customer who starts the workflow. The driver draws
  the value by the shares of the profile.
- **The aggregate.** It carries the documents of a request, so its row has the size of
  `aggregate.size-bytes`. Give it the attributes which reach the BPMS, with values of the size the
  user named.
- **The simulator.** It plays every neighbour system of the model, and it runs the driver.

Name the project and its modules after the use case of the model, not after the blueprint. Keep
every Maven module of the blueprint which the model needs.

Tell the user plainly what this application is: the model of their process, driven with handlers
which do nothing. It finds the limits of the parts VanillaBP and the BPMS bring. It cannot find a
limit in their own code.

## What both cases need

**The stages.** The driver walks through a warm-up, a steady stage at `arrivals.per-second`, steps
of a quarter more load each, a peak and a drain. The configuration of the simulator holds the run
sizes, each with the length of a stage, the number of steps and how long the drain may take at
most. Keep the sizes of the blueprint. Add a size of your own only for a spike the profile names,
as [Answers without a key](load-profile.md#answers-without-a-key) says.

**The timers.** A timer of three days never fires in a run of four minutes. If the timer reads an
expression, from the aggregate or from a property, set its value short in the configuration of the
run, so the timer fires within one stage. The blueprint's payout run shows how. If the timer is a
literal duration in the model of a real application, leave the model alone and list the timer
under what the run does not measure. In the copy of a generated test application, turn the literal
into an expression that reads the aggregate, as the blueprint `bpmn-timer` shows.

**The meters.** The driver reads the queues where the application publishes them anyway: the
actuator in the Prometheus format. Without the actuator, every queue reads as a dash. The
blueprint's `AGENTS.md` names the dependency, the endpoint and the setting
`vanillabp.metrics.gauge-cache`. The configuration of the simulator names the meter of the
connection pool and its setting. Change both if the application uses another pool than the one of
the blueprint's twin.

**The JMX port.** The run asks the JVM of the application for a full garbage collection twice, so
the two live sets can be compared. It does this over JMX, the management interface every JVM has.
Open the port for the run only, on localhost and as the blueprint shows. Never open it like this
on a machine other people can reach.

**The database.** Use a file database, as the blueprint does, or the database of the application.
Never use one in memory. It lives in the heap, every finished workflow stays there, and the report
reads that as a live set which never comes back.

**The test.** Copy the test which starts a tiny run, and the plugins which start the simulator for
it. Put them into the plain `<build>`, not into a profile which switches itself on. Such a profile
switches off the BPMS profile which is active by default. The test proves that the driver starts,
walks through every stage and finishes. Never assert a number of the run. Give every test class
which starts an application the output suppression of `io.vanillabp:test-utils`, as step 6 of the
skill `vanillabp` shows.
