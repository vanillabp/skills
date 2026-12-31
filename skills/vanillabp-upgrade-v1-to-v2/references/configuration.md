# Configuration

## `default-adapter` becomes `prioritized-adapters`

Version 1 named the adapter of a module. Version 2 names an order of adapters, because several
BPMS (business process management systems) may serve one application. That makes BPMS migration
a change of configuration. The key exists at the same three levels as before.

```yaml
# before
vanillabp:
  default-adapter: camunda7
  workflow-modules:
    ride:
      default-adapter: camunda7
      workflows:
        RideProcess:
          default-adapter: camunda7

# after
vanillabp:
  prioritized-adapters:
    - camunda7
  workflow-modules:
    ride:
      prioritized-adapters:
        - camunda7
      workflows:
        RideProcess:
          prioritized-adapters:
            - camunda7
```

The first entry starts new workflows, and the others are asked for workflows started earlier.
The most specific value which is not empty wins as a whole. So a workflow's list replaces the
module's list. The two are not merged.

## Workflow modules are declared by a descriptor file

Version 1 knew three ways to name a workflow module: `spring.application.name` for applications
with one module, the name of the module's configuration file, or a static bean method which
declares the id together with the module's properties class.

```java
// version 1
@Bean
public static WorkflowModuleProperties ModuleProperties() {

    return new WorkflowModuleProperties(
            LoanApprovalProperties.class,
            LoanApprovalProperties.WORKFLOW_MODULE_ID);

}
```

Version 2 wants the id stated explicitly, and in one place. So a module travels with its own
artifact, and is found the same way on both platforms. Add a text file whose content is the
module id:

```
src/main/resources/META-INF/workflow-module      # content: loan-approval
```

Delete the bean method afterwards. `WorkflowModuleProperties` no longer exists, so a project
which keeps it does not compile. The properties class it named stays as it is, because binding
a module's own configuration has not changed.

One file per workflow module, placed in the artifact which implements that use case. An
application without any descriptor is treated as one single global module. So the file turns a
use case into a module of its own.

Keep the ids you had.

## Adapter settings move to `vanillabp.adapters.<id>.*`

In version 1 an adapter's settings lived per workflow module, and the BPMS' own Spring
integration configured its connection. In version 2 an adapter id names one BPMS instance.
Everything that instance needs lives in its own section, which VanillaBP owns. No Spring
configuration of the BPMS takes part.

```yaml
# before (Camunda 8, connection via the Camunda Spring SDK)
camunda:
  client:
    mode: self-managed
    zeebe:
      grpc-address: http://localhost:26500
vanillabp:
  default-adapter: camunda8
  workflow-modules:
    ride:
      adapters:
        camunda8:
          task-timeout: PT5M

# after
vanillabp:
  prioritized-adapters:
    - camunda8
  adapters:
    camunda8:                 # the id; 'type' may be omitted because the id IS the type
      mode: self-managed
      rest-address: http://localhost:8080
      job-timeout: PT5M       # adapter-wide default, overridable per module, workflow and task
```

An id which is not an adapter type needs `vanillabp.adapters.<id>.type`. That is how two
instances of the same BPMS are told apart:

```yaml
vanillabp:
  prioritized-adapters:
    - saas          # new workflows start here
    - onprem        # existing workflows may still live here
  adapters:
    saas:
      type: camunda8
      mode: saas
      cluster-id: ...
    onprem:
      type: camunda8
      rest-address: http://camunda.internal:8080
```

The adapter decides the exact keys. See the
[Camunda 7](https://github.com/vanillabp/camunda7-adapter/wiki/Configuration),
[Camunda 8](https://github.com/vanillabp/camunda8-adapter/wiki/Configuration)
and
[Process-Engine-API](https://github.com/vanillabp/process-engine-api-adapter/wiki/Configuration)
wikis.

## Key by key

| Version 1 | Version 2 | Note |
|---|---|---|
| `vanillabp.default-adapter` | `vanillabp.prioritized-adapters` | a list now, at all three levels |
| `vanillabp.workflow-modules.<m>.default-adapter` | `vanillabp.workflow-modules.<m>.prioritized-adapters` | |
| `…workflows.<w>.default-adapter` | `…workflows.<w>.prioritized-adapters` | |
| `vanillabp.workflow-modules.<m>.adapters.<id>.resources-location` | unchanged but optional | derived as `classpath*:<module>/processes/<adapter>` |
| `camunda.bpm.*` (Camunda 7 engine) | `vanillabp.adapters.<id>.*` | the adapter runs the plain engine itself, so the Camunda Spring Boot starter is gone |
| `camunda.bpm.generic-properties.properties.history-cleanup-batch-window-start-time`, `…-end-time` and `…history-cleanup-degree-of-parallelism` (Camunda 7) | `vanillabp.adapters.<id>.history-cleanup.window-start`, `window-end` and `degree-of-parallelism` | from 2.1 on. The times are times of the day as `HH:mm`, written in quotes, because YAML reads `22:00` as a number. Without a window the engine deletes no history, as in version 1, and the start says so in one line |
| `camunda.client.*`, `zeebe.client.*` (Camunda 8) | `vanillabp.adapters.<id>.*` | `mode`, `rest-address`, `grpc-address`, `prefer-rest-over-grpc`, `tenant-id`, `cluster-id`, `region`, `client-id`, `client-secret` |
| `…adapters.camunda8.task-timeout` | `job-timeout` | configurable at adapter, workflow-module, workflow and task level |
| `…adapters.camunda7.use-bpmn-async-definitions` | removed | the adapter sets `asyncBefore` and `asyncAfter` itself at parse time, and no property hands them back to the model. 2.0 does this for service, send, business rule, script, user and receive tasks only. So in 2.0 a message throw or message end event with an implementation needs both flags in the model, or a failure behind it sends the message again. From 2.1 on the adapter sets the boundaries of version 1 on every element. A flag of the model on a gateway, start, catch or boundary event, subprocess, call activity, plain or manual task then does not count, and one DEBUG line per process names it. The [Camunda 7 upgrade notes](https://github.com/vanillabp/camunda7-adapter/blob/main/UPGRADE.md#which-elements-have-a-transaction-of-their-own) list the elements to check |
| `…adapters.<bpms>.tenant-id` | `vanillabp.adapters.<id>.tenant-id` | the tenant belongs to the BPMS instance now rather than to the workflow module, and without it the module id is used exactly as in version 1 |
| `…adapters.<bpms>.use-tenants: false` | `vanillabp.adapters.<id>.name-clash-avoidance: none` | one concept replaces it, see below |
| `…adapters.camunda8.task-id-as-hex-string` | removed | not a property to move but DATA to migrate: version 2 reads task ids decimally and no setting changes that, so the ids the application stored while this was on have to be converted. The adapter names the setting where one turns up |
| `vanillabp.allow-connectors` | `vanillabp.adapters.<id>.allow-connectors` | the key moved under the adapter, because connectors are a Camunda 8 concept. The three levels are the ones you had, adapter, workflow module and workflow, and the default is still `false`. The most specific configured value now wins in both directions, where version 1's booleans could only switch the rule on. A user task built from an element template stays wired too, so it needs a `@WorkflowTask` method where version 1 passed it over, and every boot of a module which allows connectors warns about what it handed over |
| `…adapters.camunda8.retry-backoff` | `vanillabp.adapters.<id>.retry-backoff` | the same thing it was, the backoff of a failed job, resolvable per workflow module, workflow and task as before. It has a DEFAULT now (`PT10S`, where version 1 sent none unless configured). The `retryBackoff` task header of the model is read as before, and where a task carries both, the TASK-level property wins. Every level above the task loses to the header, so a value you move up into adapter or module configuration during the upgrade is overruled by a header you meant to retire. A header which is no ISO-8601 duration warns once per element and leaves the configured value in force |
| `vanillabp.resilience.*` | removed | never consumed, and retry settings return per adapter with their first consumer, which is the row above |

## Keys version 1 did not have and an upgrade may still need

Four settings have no version 1 name, so the table above does not have them. Each answers a
question an upgraded application can run into.

`vanillabp.workflow-modules.<m>.workflows.<w>.allow-full-sync-with-bpms` decides whether a
workflow may hand its whole aggregate to the BPMS. A version 1 application annotated nothing.
So it meets this line at its first start, unless it says what its models need instead. The
permission belongs to the single workflow and is not inherited.

`vanillabp.adapters.<id>.serialization-format` is the Camunda 7 key for a value which the
engine has no variable type of its own for: a nested value, and a `BigDecimal`, `BigInteger` or
`Float`. Such a value becomes an object variable, stored in the format the engine was told to
use. The format needs a Camunda dataformat plugin on the classpath. Name the plugin under
`vanillabp.adapters.<id>.engine-plugins`. Or contribute a `ProcessEnginePlugin` bean, where it
needs more than a constructor without arguments. Without a format the engine falls back to Java
serialization. That means a blob in Cockpit, and your classes in the engine's database. You can
set the format per workflow, workflow module and adapter.
[What becomes of a shared value](https://github.com/vanillabp/camunda7-adapter/wiki/What-becomes-of-a-shared-value)
has the formats, the plugin and what each format cannot carry.

`vanillabp.adapters.<id>.startup-wait` is how long the Camunda 8 adapter waits for its cluster
to answer while the application boots. The default is `PT10M`, and `PT0S` is what version 1
did. It sits at the adapter and nowhere else, because a cluster belongs to no workflow module.

`vanillabp.adapters.<id>.beans-in-expressions` is the Camunda 7 key, from 2.1 on, which lets an
expression in a model reach the Spring beans of the application. Version 1 always allowed that,
so it needed no key. Now the default is `false`, and a model which names a bean ends the start.
It sits at the adapter only, and it exists on Spring Boot only.
[Behavior changes](behavior-changes.md#camunda-7-specifically) says when an upgrade needs it.

## Keeping workflow modules apart: choose a mode

Version 1 kept a workflow module apart by a BPMS tenant, and let you switch that off per
module. Version 2 makes it one explicit setting with three values:

```yaml
vanillabp:
  adapters:
    camunda7:
      name-clash-avoidance: by-adapter   # tenant per workflow module, version 1's behavior
      # name-clash-avoidance: use-prefix # no tenant, VanillaBP prefixes the identifiers
      # name-clash-avoidance: none       # nothing is scoped, the old 'use-tenants: false'
```

Both Camunda adapters default to `by-adapter`, which is version 1's behavior. So an application
which ran version 1 with the defaults keeps its tenants without configuring anything. Where
`none` applies, the adapter logs a WARN per workflow module, which names the alternatives.
`accept-unscoped-identifiers: true` records that decision.

Two settings which used to fit together now contradict each other, and the boot says so. A
`tenant-id` without any level which uses `by-adapter` fails, because the deployment would
ignore the configured name. Where `by-adapter` does apply, Camunda 8 also asks the cluster
whether the tenant can be used at all, before it deploys.

Four notes for upgraders:

- Camunda 7: nothing to do where version 1 ran with its defaults. It deployed every workflow
  module into a tenant named after it. `by-adapter` deploys into the same one. So the
  identifiers the engine answers by stay what they were.
- Camunda 7 and Camunda 8 with `use-tenants: false`: this is the case which needs a line. Those
  workflows carry no tenant, the default deploys into one, and nothing would be found any more.
  Set `name-clash-avoidance: none`. On Camunda 7 the adapter counts the workflows the
  configuration will not reach, and warns at every start. So a missed case is noticed, not
  silent. But it is only a warning, because the last step of a BPMS migration also leaves old
  workflows behind.
- Camunda 8 without multi-tenancy: a cluster started from the standard image rejects a tenant
  id. So the boot ends with a message which names both ways out: `use-prefix` to keep the
  modules apart without a tenant, and `none` where the identifiers are unique anyway. An
  application which ran an early VanillaBP 2 version, whose adapter put everything into the
  default tenant, also belongs to the `none` case.
- Process-Engine-API: that BPMS has no tenants, so `by-adapter` cannot work there. The adapter
  fails the boot until you choose `use-prefix` or `none`. It never had a version 1 release, so
  this is not an upgrade question.

Switching to `use-prefix` changes the identifiers the BPMS sees. So it is a migration, not a
change of a property. Read
[how name clashes are avoided](https://github.com/vanillabp/adapter-platform-integration/wiki/Workflow-modules#how-name-clashes-are-avoided)
first.

## What you may now delete

An application with one adapter dependency and one workflow module needs no `vanillabp.*`
property at all, because the classpath is the configuration. The adapter section, the module
section and `resources-location` are all derived. Only what the BPMS itself needs remains, such
as a cluster address. Everything you configured explicitly keeps working.

Where the application comes from a Camunda 8 adapter of 1.6.3 or earlier, two tables are left
behind as well: `CAMUNDA8_DEPLOYMENTS` and `CAMUNDA8_RESOURCES`, or two MongoDB collections of
the same names. That adapter kept its own record of what it had deployed, so it could read the
models of older process versions again. 1.7.0 dropped it, and version 2 asks the cluster
instead. After the upgrade nothing reads them, and they hold every BPMN the application ever
deployed. So point the user at them. The user decides whether to drop them. Do not do it for
them.

## A new section: the outbox

Adapters of remote BPMS (Camunda 8 and Process-Engine-API) start workflows in two phases,
through a transaction outbox. The Camunda 7 adapter does it as well, although its engine is
embedded: every operation which moves a workflow on runs after your commit, see
[behavior-changes.md](behavior-changes.md). So a Camunda 7 application needs the outbox too.
It works out of the box, the store is created automatically, and you can tune it with
`vanillabp.outbox.*`. Read
[what it guarantees](https://github.com/vanillabp/adapter-platform-integration/wiki/Spring-Boot-integration#what-the-outbox-guarantees)
before you go to production, because operations has to watch for blocked entries.
