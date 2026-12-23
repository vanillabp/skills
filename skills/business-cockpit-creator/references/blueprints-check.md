# Running the cockpit against the blueprints

*Part of the description in [`../SKILL.md`](../SKILL.md).*

Run the generated user interface against a running cockpit with workflow modules. As workflow
modules, use the Business Cockpit blueprints in the `vanillabp-blueprints` organisation. They do not
wait for a generated cockpit.

The blueprints are public, in `https://github.com/vanillabp-blueprints/blueprints`. If your
environment does not let you clone it, ask the user to allow it; do not leave the blueprints out.
Each blueprint below `blueprints-cockpit/` whose name ends in `-application`, for example
`cockpit-user-task-application`, `cockpit-workflow-details-application` and
`cockpit-header-extension-application`, is a runnable Spring Boot application in its folder
`springboot`. It takes the workflow module and the jar of its user interface, serves both and
reports to a cockpit. Its README says, under "Running it", which jars to install first and how to
start it with a cockpit. Instead of the cockpit of its `docker-compose.yaml`, point it at your
backend: the address of your cockpit and the user of `Q-BPMS-API-USER` go below
`vanillabp.cockpit.rest` in its `application.yaml`, and the address of your cockpit into
`<module>.cockpit.base-url`.

The three applications all listen on port 8080 and all bring the workflow module `loan-approval`.
A cockpit keeps one address per module id, so they cannot run side by side. Start one, check what
it shows, stop it, then start the next. Give it a free port with `--server.port`, and tell the
cockpit the new address with
`--vanillabp.workflow-modules.loan-approval.cockpit.workflow-module-uri=http://localhost:<port>/loan-approval`.
Each application keeps its loans in an in-memory database. The cockpit keeps the user tasks and
cases of an earlier run, but the application no longer knows them. So a test looks for the rows
of the loan it started in this run, by the id the start address answers.

The blueprints are built against the releases of VanillaBP, `2.0.1`, and of the Business Cockpit,
`1.0.0`, the version which
[What needs a newer cockpit](rough-edges.md#what-needs-a-newer-cockpit) names. Both come
from Maven Central, so a blueprint needs no extra repository and no token. Missing jars are no
reason to leave `EXT-058` out.

Where a blueprint draws the title of a user task, it takes the text
of the user's language, so the blueprints load in your cockpit with any kit version. They are built against the VanillaBP kit `@vanillabp/bc-module-kit`, a
small npm package in plain JavaScript from its own repository
(`vanillabp/business-cockpit-module-kit`). It holds the minimum of the contract: the four data
entries and their export names, the area `all`, the manifest, the event protocol,
`defineBcElement` and `bc-check-entries`. The blueprints test their modules with the second package
of that repository, `@vanillabp/bc-module-host`, a minimal host which loads a module part the way
[module-loading.md](module-loading.md) describes. Both packages are on
npmjs.com as pre-release versions, until version 1.0 is published.

Always name these two packages with their exact version, in every `package.json` you write, never with a
range and never without a version. Take the version the blueprints name in their `package.json` (for example
`blueprints-cockpit/cockpit-user-task-frontend/react/package.json` in `vanillabp-blueprints/blueprints`), or
ask npm for the newest one:

```bash
npm view @vanillabp/bc-module-kit dist-tags
```

Take the version of the tag `latest`.

The module kit you generate does not take the VanillaBP kit in. Together with the types library
below it, it is the one contract of this cockpit. It covers the VanillaBP kit as its minimum, with
the same names, and adds what only this user interface knows, such as its `ui-uri-type` values,
`Header` or the areas of a page (`PKG-043`). So a blueprint which passes against the VanillaBP kit
loads in every generated cockpit. A blueprint that offers a `Header` or
areas your cockpit does not have still loads, only without that part. One of the blueprints shows
user tasks, one shows a workflow details page, and one shows an extension of the header.

The specs of the UI repository that test the parts of the modules run against the running cockpit
as well: module loading, the extension points and the columns of the modules. Give the fixtures of
the end-to-end tests a switch, for example `BC_COCKPIT_URL`, that changes four things. The user logs
in at the identity provider instead of the simulator. The reports carry the BPMS API user. The test
modules register with the address of a small server of their built files, because the cockpit
forwards `/wm/<id>/` to that address. A test removes a module by registering it again with a group
nobody has, because the BPMS API cannot remove one. Two things differ from the simulator. A running
cockpit keeps its rows, so a run starts by emptying the user tasks and cases in its MongoDB. And the
update stream reports a new task a moment after the list loaded, so the list reads its rows again
while the test looks at them. A test that waits for a request must wait until the browser asked
for it, never only for a state of the page.

The blueprints hold what fits most organisations. The extension points and areas your interview
chose fit this one cockpit and may not be in any blueprint. The end-to-end tests of the UI
repository test them with its three test modules, see
[project.md](project.md#the-three-test-modules) (`PKG-056`).
