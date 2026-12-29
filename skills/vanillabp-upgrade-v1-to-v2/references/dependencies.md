# Dependencies

## Runtime

| | Version 1 | Version 2 |
|---|---|---|
| Java | 17 | 21 |
| Spring Boot | 3.x, and 4.1 or 4.2 with the last releases | 4.2 |
| Quarkus | not supported | 3.40 with 2.0, 4.0 from 2.1 on |

The target is Spring Boot 4.2. VanillaBP 2 is built and tested against it, and it runs on Spring
Boot 4.1 as well.

VanillaBP 2.0 is built on Quarkus 3.40. From 2.1 on it needs Quarkus 4, and there is no later
release for Quarkus 3. An application on Quarkus 3 moves to Quarkus 4 and to VanillaBP 2.1 in one
step. The API and the keys of VanillaBP stay the same. The work comes from Quarkus itself, and
`quarkus update` does most of it. After that, read the WARN lines of the first start: an old
`quarkus.*` key does not stop the start, Quarkus only ignores it. For example,
`quarkus.hibernate-orm.database.generation` is now
`quarkus.hibernate-orm.schema-management.strategy`. With the old key no table is created, and the
first statement fails later. The
[upgrade notes](https://github.com/vanillabp/adapter-platform-integration/blob/main/UPGRADE.md) of
the platform say more.

An application below Spring Boot 4.2 first moves to 4.2 on VanillaBP 1. These are the last
releases of version 1. They were built against Spring Boot 4.1, and `spring-boot-support` and the
Camunda 8 adapter start on 4.2 the same way. If one of them does not start on 4.2, take Spring
Boot 4.1 for this first step. Upgrade them together with Spring Boot:

| Artifact | Version |
|---|---|
| `io.vanillabp:spring-boot-support` | 1.4.0 |
| `org.camunda.community.vanillabp:camunda7-spring-boot-adapter` | 1.6.0 |
| `org.camunda.community.vanillabp:camunda8-spring-boot-adapter` | 1.10.1 |
| `io.vanillabp.businesscockpit:camunda7-spring-boot-adapter` or `camunda8-spring-boot-adapter` | 0.4.3 |

Spring Boot 4 split `spring-boot-autoconfigure` into modules. So some Spring imports of your
own code move. `@EntityScan`, for example, goes from
`org.springframework.boot.autoconfigure.domain` to
`org.springframework.boot.persistence.autoconfigure`. The test slices need explicit
dependencies. That is Spring's change, not VanillaBP's. Follow Spring Boot's own migration
guide for it.

## Renamed artifacts

The adapter artifacts were renamed from `<bpms>-spring-boot-adapter` to
`<bpms>-adapter-spring-boot`. The Camunda 7 and Camunda 8 adapters also changed their groupId,
from `org.camunda.community.vanillabp` to `io.vanillabp`. Every adapter now has a Quarkus
artifact as well.

```xml
<!-- before (Spring Boot, Camunda 7) -->
<dependency>
  <groupId>org.camunda.community.vanillabp</groupId>
  <artifactId>camunda7-spring-boot-adapter</artifactId>
  <version>1.x.x</version>
</dependency>

<!-- after -->
<dependency>
  <groupId>io.vanillabp</groupId>
  <artifactId>camunda7-adapter-spring-boot</artifactId>
  <version>2.0.1</version>
</dependency>
```

| BPMS | Spring Boot | Quarkus | Version |
|---|---|---|---|
| Camunda 7 | `io.vanillabp:camunda7-adapter-spring-boot` | `io.vanillabp:camunda7-adapter-quarkus` | `2.0.1` |
| Camunda 8 | `io.vanillabp:camunda8-adapter-spring-boot` | `io.vanillabp:camunda8-adapter-quarkus` | `2.0.1` plus the cluster line, e.g. `2.0.1-8.9` |
| Process-Engine-API | `io.vanillabp:process-engine-api-adapter-spring-boot` | `io.vanillabp:process-engine-api-adapter-quarkus` | `2.0.1` |

Adapters are released on their own, apart from the platform, so they carry their own version.
Let `io.vanillabp:vanillabp-bom` manage the platform artifacts, and pin the adapter version
separately.

## The Camunda 8 version carries the cluster line

The Camunda 8 adapter is published once per minor version of Camunda 8, and that minor version
is part of its version. A coordinate written without it resolves to nothing:

```xml
<dependency>
  <groupId>io.vanillabp</groupId>
  <artifactId>camunda8-adapter-spring-boot</artifactId>
  <version>2.0.1-8.9</version>
</dependency>
```

The cluster the application talks to decides which suffix belongs there. Camunda promises that
a client works against clusters of its own version and newer. It says nothing about the other
direction. So the client a build was compiled against is the lowest cluster version that build
accepts. The rule which follows: take the line whose client version is at or below your
cluster's minor version.

Today there are three released lines. `-8.10` is the current one and gets everything, `-8.8` and
`-8.9` get bugfixes only. So a cluster on 8.10 or newer asks for `-8.10`, one on 8.9 for `-8.9`,
and one on 8.8 for `-8.8`. Read the lines and their client versions from the table in the
[adapter's wiki](https://github.com/vanillabp/camunda8-adapter/wiki#which-release-line-to-use),
not from here.

A preview line joins them while Camunda publishes pre-releases of the next minor version. Today
that is 8.11. It is built against such a pre-release and never released. It only has a snapshot,
for example `2.x.y-8.11-SNAPSHOT`. Do not choose it for the upgrade of an application which runs
in production.

A line lives as long as Camunda maintains its minor version, not only until the
next minor version goes GA.

Nothing in your code depends on which line you pick. The methods are the same on all of them,
and a call your cluster cannot serve fails with a message which names your line. Moving to
another line means upgrading the cluster. So it is one decision, not two.

Where the project uses Renovate, extend the preset the adapter ships
(`github>vanillabp/camunda8-adapter//renovate/camunda8-lines.json`). It
reads the suffix as a compatibility value and never changes it on its own. So no automatic
update moves the application to a minor version of the cluster it does not run.

## One dependency or two

On Spring Boot the adapter brings the platform integration along, so one dependency is enough.
On Quarkus both VanillaBP and the adapter are Quarkus extensions, so both are explicit
dependencies.

Application modules which must not depend on a specific BPMS use the support modules
`io.vanillabp:vanillabp-spring-boot-support` or `io.vanillabp:vanillabp-quarkus-support`. They
bring the business SPI `io.vanillabp:vanillabp-integration-spi` along.

Declare only what the module uses directly, and let the rest come transitively. A support module
or an adapter brings `io.vanillabp:spi-for-java` along, so a module which depends on
`vanillabp-spring-boot-support`, `vanillabp-quarkus-support` or an adapter drops an explicit
`spi-for-java` dependency. Version 1 projects often carry one. After the swap, run
`mvn dependency:tree` and remove every VanillaBP dependency which also arrives through another one.

## Persistence needs no dependency change

Version 1 stored workflow aggregates through Spring Data, either JPA or MongoDB, and a
repository for the aggregate had to exist. Version 2 does both out of the box, so an upgraded
project changes nothing here. On Quarkus the built-in support is wider than it was. VanillaBP
itself stores an aggregate which a Panache repository manages, one written as a Panache active
record for JPA or MongoDB, and one which a Spring Data repository manages.

A persistence of your own is new in version 2. Its SPI,
`io.vanillabp.integration.spi.AggregatePersistenceAware`, did not exist in version 1. So no
version 1 project implements it, and the upgrade never has to move or rename it. It only
becomes interesting if you want a persistence of your own, now that you can have it.
