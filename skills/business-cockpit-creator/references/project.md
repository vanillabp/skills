# The generated project

*Part of the description in [`../SKILL.md`](../SKILL.md).*

The skill fills two repositories, and each one needs only one build tool.

- The UI repository is one npm repository with npm workspaces. Every npm package of the cockpit is
  a workspace of it: the types library, the module kit, the module host, the theme, the user
  interface and the dev shells. It also builds the UI jar, the types jar and an nginx image. It has
  no `pom.xml`, and its build needs no Java.
- The backend repository is built with the Java build tool of the interview (`Q-BUILD-TOOL`),
  Maven or Gradle. When the skill creates it (`Q-BACKEND`), it is one project: the cockpit
  application on the `business-cockpit` library, without modules and without a parent. The
  application pulls the UI jar as an ordinary dependency. The repository has no `package.json`. See
  [backend.md](backend.md).

When the organisation keeps a backend of its own, the skill fills only the UI repository.

Many companies run build agents that have either npm or a Java build tool, not both. Many also
treat a build that downloads a second tool chain later, like `frontend-maven-plugin` or the Gradle
plugin `com.github.node-gradle.node` do, as a security risk. Keeping npm and the Java build apart
avoids both problems, and a release of the backend stays an ordinary Maven or Gradle release.

This page says "Maven repository" for the place the jars come from and go to, for example Maven
Central, Nexus or Artifactory. That is the format of the repository, not the build tool. Gradle
reads from and publishes to the same Maven repositories, so these parts are the same for both
answers of `Q-BUILD-TOOL`.

1. [The UI repository](#the-ui-repository)
2. [The npm workspaces](#the-npm-workspaces)
3. [The user interface bundle](#the-user-interface-bundle)
4. [The UI jar](#the-ui-jar)
5. [The types jar](#the-types-jar)
6. [Uploading the jars into the Maven repository](#uploading-the-jars-into-the-maven-repository)
7. [The nginx image](#the-nginx-image)
8. [The backend repository](#the-backend-repository)
9. [Testing without Java](#testing-without-java)
10. [The types library](#the-types-library)
11. [The module kit](#the-module-kit)
12. [The module host](#the-module-host)
13. [The theme library](#the-theme-library)
14. [The dev shell libraries](#the-dev-shell-libraries)
15. [What the project keeps beside the code](#what-the-project-keeps-beside-the-code)

## The UI repository

```
package.json                  the workspace root: the list of workspaces, the scripts
                              that build everything, no dependencies of the code
package-lock.json             the one lock file of all workspaces
.npmrc                        points the organisation's scope to its npm registry
renovate.json                 groups the updates of a framework across the workspaces
INTERVIEW.md                  the answers of the interview
CHECKLIST.md                  the checklist, see ../SKILL.md
packages/
  bc-types/                   <scope>/bc-types: the data of the GUI API, the interfaces a
                              part of a module gets, such as BcUserTask, and the constants;
                              no dependencies
  bc-module-kit/              <scope>/bc-module-kit: what a workflow module installs; the
                              runtime helpers, and the types of bc-types again
  bc-module-host/             <scope>/bc-module-host: the registry, the loader and the
                              cockpit's side of the event protocol
  bc-theme/                   <scope>/bc-theme, the colours, fonts and logo of Q-THEME
  ui/                         the cockpit user interface
  bc-dev-shell-<framework>/   <scope>/bc-dev-shell-<framework>, one per framework of the modules
scripts/
  fetch-openapi.mjs           loads the OpenAPI files from the jars of the cockpit
  check-texts.mjs             fails the build when a language file misses a key
  set-version.mjs             writes one version into every workspace
  publish-snapshot.mjs        publishes a snapshot with the next counter
  publish-release.mjs         publishes a release version as it is
jars/
  build-jars.mjs              builds the UI jar and the types jar
  types-jar.mjs               what lies in the types jar and in its sources jar
  java-constants.mjs          writes the Java class of the types jar, without a JDK
  types-jar.test.mjs          reads the constants back and compares them with ui-uri-types.json
  publish-jars.mjs            uploads a release into the Maven repository, installs a snapshot locally
docker-compose.yaml           the local npm registry, when there is no registry of its own
verdaccio/
  config.yaml                 its configuration, see The local registry
docker/
  Dockerfile                  the nginx image for a separate deployment
  nginx.conf.template
e2e/                          the end-to-end tests, one per checklist item, and the
                              measurement of the lists, see behaviour.md
  simulator/                  the TypeScript simulator of the cockpit user interface and
                              of the dev shells
  modules/                    the three test modules; see Testing without Java
  compare/                    a workspace: the tests that compare a part in the cockpit
                              and in a dev shell, see dev-shell.md
```

The packages are separate npm packages, each a workspace of the same repository. A dev shell needs
its framework as a peer dependency, and the module kit must not have one: a workflow module in Vue
must not be forced to install React. One package with subpath exports, such as `<scope>/bc/kit`
and `<scope>/bc/dev-shell-react`, would also work, because tree shaking drops the parts a module
does not use. But its peer dependencies would still name every framework, so separate packages are
cleaner.

### Why the cockpit has its own module kit and host

VanillaBP publishes a module kit and a host of its own, `@vanillabp/bc-module-kit` and
`@vanillabp/bc-module-host`, from the repository
[`vanillabp/business-cockpit-module-kit`](https://github.com/vanillabp/business-cockpit-module-kit/tree/main/packages).
That repository exists so that the Business Cockpit blueprints build without a generated cockpit.
It holds only the minimum every cockpit knows.

Every generated user interface gets its own copy of both packages, `<scope>/bc-module-kit` and
`<scope>/bc-module-host`, in `packages/`. Parts of them come from the interview: the extension
points beyond the minimum, such as `Header` and `Pages` (`Q-EXTENSION-POINTS`), the areas of a page
(`Q-TASK-PAGE-AREAS`, `Q-WORKFLOW-PAGE-AREAS`), the names of the functions those entries export,
and the `ui-uri-type` values (`Q-UI-URI-TYPE`). A module of the organisation installs the
cockpit's own kit, never the VanillaBP one.

The copy keeps the whole minimum of the VanillaBP kit, with the same names and the same behaviour:
`USER_TASK_LIST`, `WORKFLOW_LIST`, `USER_TASK_FORM`, `WORKFLOW_PAGE`, `DATA_ENTRIES`,
`EXPORT_NAMES` and `AREA_ALL`, the manifest, the event protocol, `defineBcElement` and
`bc-check-entries`. It only adds. `EXPORT_NAMES` holds the four minimum entries and the extension
points of the interview, and `DATA_ENTRIES` is its keys, so `bc-check-entries` of the copy checks
every data entry of the cockpit without `--data-entry`. So a blueprint built against the VanillaBP kit still loads in the
generated cockpit, see [types.md](types.md#the-vanillabp-kit-is-the-minimum). The copy does not
depend on the VanillaBP packages and does not bundle them. It is written from this description,
like the rest of the user interface.

### Which package holds what

There is one place for each name, so no name has two sources:

|         Package          |                                                                                                                                                           What it holds                                                                                                                                                            |   Depends on    |
|--------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|-----------------|
| `<scope>/bc-types`       | the data of the GUI API, generated from the OpenAPI files; the interfaces a part of a module gets, such as `BcUserTask`, `BcWorkflow` and the functions the cockpit offers; the other types; and every constant: entries, export names, areas, `ui-uri-type` values, event names, action names, error codes, names of theme tokens | nothing         |
| `<scope>/bc-module-kit`  | the runtime helpers a module needs: `defineBcElement`, the names of the web components, the module's side of the event protocol, the manifest functions, `bc-check-entries`; it exports the types and constants of `bc-types` again                                                                                                | `bc-types`      |
| `<scope>/bc-module-host` | the registry of modules, the central loader, the check of new builds and of the names of the web components, ask, load and draw, and the cockpit's side of the event protocol                                                                                                                                                      | `bc-module-kit` |

A workflow module depends on the module kit only. It gets every type and constant from there and
never names `bc-types` itself. The types library is the base the kit is built on, and the types
jar is built from its `ui-uri-types.json`, see [The types jar](#the-types-jar).

The kit ships runtime code and type declarations. A workflow module needs its runtime code:
`defineBcElement`, the module's side of the event protocol, the manifest functions and
`bc-check-entries`. The types reach the module as `.d.ts` files, because types do not exist at run
time.

The GUI API client is generated at build time into `packages/ui` and into each dev shell, see
[gui-api.md](gui-api.md#generating-the-client). It is not committed. `scripts/fetch-openapi.mjs`
loads the two OpenAPI files first. They are not written by hand in the UI repository. They come out
of the released jars of the Business Cockpit:

- the `official-gui-api` is `v1.yaml` at the root of the jar
  `io.vanillabp.businesscockpit:official-gui-api-server`,
- the cockpit's own file is `api/gui/v1.yaml` in the jar
  `io.vanillabp.businesscockpit:business-cockpit`.

So the user interface depends on the cockpit backend. The version of `Q-COCKPIT-VERSION` must be
built and deployed to a Maven repository before the UI repository can build. The script reads the
jars from the Maven repository of the interview (`Q-COCKPIT-VERSION`, `Q-COCKPIT-REPOSITORY`). By
default that is Maven Central, which needs no token. Only a company repository with a login needs
one, from the environment variable the interview names.

## The npm workspaces

The UI repository uses npm workspaces. npm has them since version 7, so no other tool is needed,
neither pnpm nor Lerna. The root `package.json` lists the workspaces:

```json
{
  "name": "business-cockpit-ui-root",
  "version": "1.4.0",
  "private": true,
  "workspaces": [
    "packages/bc-types",
    "packages/bc-module-kit",
    "packages/bc-module-host",
    "packages/bc-theme",
    "packages/ui",
    "packages/bc-dev-shell-*",
    "e2e/compare"
  ]
}
```

Every npm package of the repository is a workspace. A new npm package, for example a second theme,
becomes one more entry in this list, not a repository of its own. The backend stays outside, see
[The backend repository](#the-backend-repository).

One `npm ci` at the root installs every workspace. There is one `package-lock.json`, at the root,
and no workspace has a lock file of its own. Each workspace still has its own `package.json` with
its own dependencies, so a dev shell for Vue never pulls React into the user interface.

### How the workspaces depend on each other

A workspace names another workspace as an ordinary dependency. The module kit names the types
library, the host names the kit, and the user interface names the host, the kit and the theme.
Between two releases the version is a snapshot such as `1.4.0-SNAPSHOT`, and a workspace names the
others with a range over the snapshots of that version:

```json
"dependencies": {
  "<scope>/bc-module-host": ">=1.4.0-SNAPSHOT <1.4.1",
  "<scope>/bc-module-kit": ">=1.4.0-SNAPSHOT <1.4.1",
  "<scope>/bc-theme": ">=1.4.0-SNAPSHOT <1.4.1"
}
```

In a release, the same dependencies name the exact version, `"1.4.0"`. `scripts/set-version.mjs`
writes the one or the other, see
[One version, each package published on its own](#one-version-each-package-published-on-its-own).

|         Workspace          |            Names these workspaces             |
|----------------------------|-----------------------------------------------|
| `bc-types`                 | none                                          |
| `bc-module-kit`            | `bc-types`                                    |
| `bc-module-host`           | `bc-module-kit`                               |
| `bc-theme`                 | none                                          |
| `ui`                       | `bc-module-host`, `bc-module-kit`, `bc-theme` |
| `bc-dev-shell-<framework>` | `bc-module-kit`, `bc-theme`                   |

npm sees that a workspace has this name and a version that matches, and links it instead of
downloading it. So every workspace builds against the others of the same commit. npm has no
`workspace:` protocol like pnpm or Yarn. The version of the workspace must match the dependency, or
npm downloads the package from the registry.

The range matches the snapshots because of a rule of semver, the versioning rules npm follows. A
pre-release version, one with a `-` after `X.Y.Z`, matches a range only when a comparator of the
range names the same `X.Y.Z` with a pre-release tag. `>=1.4.0-SNAPSHOT` does that. So
`1.4.0-SNAPSHOT`, `1.4.0-SNAPSHOT.0` and `1.4.0-SNAPSHOT.7` all match, and `1.4.0` does as well.
A pre-release of another version, such as `1.4.1-SNAPSHOT.0`, does not. When a workflow module
installs a published snapshot of the kit, npm takes the newest published snapshot of `bc-types` of
the same `X.Y.Z` along with it. Before the first release this needs one more step, see
[The dist-tag latest before the first release](#the-dist-tag-latest-before-the-first-release). With a
release of the kit, it takes `bc-types` of exactly that
version.

### The order of the build

`npm run build --workspaces` runs the build of each workspace in the order of the list in the root
`package.json`. npm does not sort the workspaces by their dependencies. So the list keeps this
order, and the root script `build` calls it:

1. `packages/bc-types`, because the kit is built on it.
2. `packages/bc-module-kit`, because the host, the user interface and the dev shells import it.
3. `packages/bc-module-host`, because the user interface loads the parts of the modules with it.
4. `packages/bc-theme`, because the user interface and the dev shells take its styles.
5. `packages/ui`, the single-page application.
6. `packages/bc-dev-shell-*`, one per framework.
7. `e2e/compare`, last, because its tests need the user interface, the dev shells and the
   simulator built, see [dev-shell.md](dev-shell.md#a-browser-test-for-it). It is private and
   builds nothing that is published.
8. After the workspaces, `npm run build:jars` builds the UI jar from `packages/ui/dist`, and the
   types jar from `packages/bc-types/ui-uri-types.json`.

### One version, each package published on its own

All workspaces have the same version, the one in the root `package.json`. Between two releases it
is a snapshot, for example `1.4.0-SNAPSHOT`. `scripts/set-version.mjs` writes a new version into
every `package.json` and into the dependencies between the workspaces, then runs `npm install` so
that the lock file follows. For a version that ends in `-SNAPSHOT` it writes the range
`">=1.4.0-SNAPSHOT <1.4.1"` into the dependencies, for a release version the exact version
`"1.4.0"`, see [How the workspaces depend on each other](#how-the-workspaces-depend-on-each-other).
A release is made like this: `set-version.mjs 1.4.0`, commit, Git tag `1.4.0`,
`npm run publish:release`, `npm run publish:jars`, then `set-version.mjs 1.4.1-SNAPSHOT` and commit
again.

Each package is published on its own, in the order of the build: the types library, the module
kit, the module host, the theme, then the dev shells. Each one needs the packages before it in the
registry. `packages/ui`, `e2e/compare` and the root have `"private": true`, so npm never publishes
them. The user interface leaves the repository as the UI jar and the nginx image, not as an npm
package. Two root scripts publish:

- `npm run publish:snapshot` builds and publishes a snapshot, see
  [Snapshot versions](#snapshot-versions).
- `npm run publish:release` builds and publishes a release version as it is, with the dist-tag
  `latest`. It stops with a message when the version ends in `-SNAPSHOT`, and npm itself refuses a
  version that is in the registry already. A version for trying something out, such as
  `1.4.0-snapshot.7` (see
  [Uploading the jars into the Maven repository](#uploading-the-jars-into-the-maven-repository)),
  is published as it is too, but with the dist-tag `next`, so `latest` stays on the newest
  release.

The packages go to the npm registry of the interview (`Q-NPM-SCOPE`), under the organisation's
scope. So they never clash with the VanillaBP packages on npmjs.com. The `.npmrc` at the root of
the UI repository points only this scope to that registry. Every other package still comes from
`https://registry.npmjs.org`:

```ini
<scope>:registry=https://npm.example.com/
```

When the interview names no registry of its own, the scope points to the local registry of this
repository instead, see [The local registry](#the-local-registry):

```ini
<scope>:registry=http://localhost:4873/
//localhost:4873/:_authToken=local-only
```

The local registry takes any token. The second line is there only because `npm publish` refuses to
run without one. It is no secret, and it works only on the developer's machine.

### Snapshot versions

`package.json` holds a version like `1.4.0-SNAPSHOT` between two releases. A version in the
registry is never published twice, so a snapshot gets a counter: `1.4.0-SNAPSHOT.0`,
`1.4.0-SNAPSHOT.1` and so on. `npm run publish:snapshot` runs `npm run build` and then
`scripts/publish-snapshot.mjs`. The script does this:

1. It reads the version of the root `package.json`. When the version does not end in `-SNAPSHOT`,
   it stops and names `npm run publish:release`. Only a version that ends in `-SNAPSHOT` gets a
   counter.
2. It asks the registry for the versions of every package it publishes, with
   `npm view <package> versions --json`. When the registry answers 404 (`E404`), the package is
   not there yet, and the package has no versions.
3. It picks the highest `1.4.0-SNAPSHOT.N` of these versions, with the package `semver`, over all
   packages together. Release versions and snapshots of another `X.Y.Z` do not count. The new
   version is `1.4.0-SNAPSHOT.<N+1>`. When there is no such version, because the registry does not
   know the package, knows only release versions, or this is the first snapshot of `1.4.0`, the
   counter is `0`. So the first snapshot is `1.4.0-SNAPSHOT.0`. Taking the highest counter over
   all packages keeps them on one version, also after a run that stopped half way.
4. It keeps the content of every `package.json` and of `package-lock.json`, then sets the new
   version with `npm version 1.4.0-SNAPSHOT.<N> --no-git-tag-version --workspaces`. The ranges
   between the workspaces stay as they are, because they match the new version.
5. It publishes each package in the order of the build, with
   `npm publish --workspace <folder> --tag snapshot`. The dist-tag `snapshot` keeps `latest` on
   the newest release, so nobody gets a snapshot without asking for it.
6. In a registry of your own it moves `latest` to the new snapshot of each package that has no
   release yet, see [The dist-tag latest before the first release](#the-dist-tag-latest-before-the-first-release).
7. It writes the kept files back, also when a publish fails. Git stays clean, and `package.json`
   holds `1.4.0-SNAPSHOT` again.

Then the script installs the types jar of the same snapshot into the local Maven repository of the
developer, with `Q-HOSTING` `embedded` the UI jar as well. It calls
`node jars/publish-jars.mjs --local` for that, see
[A snapshot goes into the local Maven repository](#a-snapshot-goes-into-the-local-maven-repository).
So after `npm run publish:snapshot` a workflow module finds the packages in the registry, and Maven
or Gradle finds the jars in the local Maven repository.

The script never unpublishes a version. A workflow module that wants the newest snapshot asks for
`<scope>/bc-module-kit@snapshot`, or names the range `">=1.4.0-SNAPSHOT <1.4.1"`. With the range, a
lock file keeps the snapshot it names, also after the next one is published. `npm update` takes the
newest one. Give it the names of all packages of the scope, also of those that come only through
another package, such as `bc-types`.

#### The dist-tag latest before the first release

A registry gives the first version of a package the dist-tag `latest`, also when it was published
with `--tag snapshot`. And npm prefers the version with `latest` whenever a range takes it. So
without the sixth step, everybody who names the range gets `1.4.0-SNAPSHOT.0` for ever, also when
`1.4.0-SNAPSHOT.7` is there. A workflow module that asks for `@snapshot` gets the new module kit, but
still the first snapshot of `bc-types`, because the module kit names `bc-types` with the range.

So the script moves `latest` along, with `npm dist-tag add <package>@<snapshot> latest`. It does this
only when both of these hold (`PKG-077`):

- The package has no version in the registry apart from snapshots such as `1.4.0-SNAPSHOT.3`. With
  any other version, `latest` stays where it is.
- The registry is one of your own: the local registry, or the one of the organisation
  (`Q-NPM-SCOPE`). The script asks `npm config get <scope>:registry`. Never do this on npmjs.com.
  There, `latest` is what everybody gets who names no version. A scope without a registry in
  `.npmrc` goes to npmjs.com as well, and npm then answers `undefined`.

### The local registry

A workflow module installs `<scope>/bc-module-kit`, `<scope>/bc-theme` and a dev shell from the
registry. Before the organisation has a registry of its own, nothing would be there. So the UI
repository brings a local npm registry: Verdaccio, a small npm registry, as the one service of its
`docker-compose.yaml`. With a registry of its own, there is no such service and no such file, and
everything below goes to that registry instead. The backend repository needs no npm registry.

```yaml
services:
  verdaccio:
    image: verdaccio/verdaccio:6.11.3
    ports:
      - "127.0.0.1:4873:4873"
    volumes:
      - ./verdaccio/config.yaml:/verdaccio/conf/config.yaml:ro
      - verdaccio-storage:/verdaccio/storage

volumes:
  verdaccio-storage:
```

Pin the image to a version, and let the tool that updates the dependencies, for example Renovate,
keep it current within the major version 6. Verdaccio 7 refuses the token `local-only` of the
`.npmrc` with 401, so `npm publish` fails there. Do not raise the major version without a login for
publishing. `verdaccio-storage` is a named volume of the compose file, so the published packages stay
when the container starts again. `docker compose down -v` empties it.

`verdaccio/config.yaml` keeps the organisation's scope in the registry itself and passes every
other package through from npmjs.com:

```yaml
storage: /verdaccio/storage
uplinks:
  npmjs:
    url: https://registry.npmjs.org/
packages:
  '<scope>/*':
    access: $all
    publish: $all
    unpublish: nobody
  '**':
    access: $all
    proxy: npmjs
log:
  type: stdout
  format: pretty
  level: warn
```

- The own scope has no `proxy`. A scope such as `@acme` may exist on npmjs.com as well, and its
  packages there must never mix with the organisation's.
- Anybody may publish to the own scope, without a login. The registry runs on the developer's
  machine only, so this is safe there and nowhere else. The `README.md` says so.
- So the port is open on `127.0.0.1` only (`PKG-078`). With `4873:4873`, Docker opens it to the whole
  network. Then somebody else could publish a higher snapshot, and the next install would run it.
  In a dev container with a Docker of its own nothing changes, because npm and the registry run in
  the same container. From the machine outside, the registry is reached by a port the editor forwards
  (`forwardPorts` in `devcontainer.json`), not by `-p` in `runArgs`. A dev container which uses the
  Docker of the machine outside does not reach the registry at `localhost`. There, start the registry
  and run npm on the machine itself.
- Nobody may unpublish. Without the line `unpublish`, Verdaccio lets everybody who may publish
  unpublish as well. The group `nobody` has no member, because the registry has no logins. So a
  published snapshot stays, and the next one gets a higher counter.

The flow on one machine, which the `README.md` of the UI repository names:

1. `docker compose up -d` in the UI repository. It starts the local registry.
2. `npm ci` and `npm run publish:snapshot` in the UI repository. The packages are now in the local
   registry. The types jar of the same snapshot is in the local Maven repository, with `Q-HOSTING`
   `embedded` the UI jar as well.
3. The backend repository builds. With `embedded` it finds the UI jar in the local Maven repository.
4. A workflow module on the same machine installs the module kit and the theme from the registry,
   with the same `.npmrc` line for the scope, and takes the types jar from the local Maven
   repository.

### Renovate

Renovate handles npm workspaces. It finds the `package.json` of every workspace, and it updates the
one `package-lock.json` at the root. It leaves the dependencies between the workspaces alone, as
long as `updateInternalDeps` stays `false`, its default.

Group the updates of a framework across the workspaces. Otherwise Renovate opens one pull request
for the user interface and another for the dev shell of the same framework, and for a while they
use two versions. With React, for example:

```json
{
  "packageRules": [
    {
      "matchPackageNames": ["react", "react-dom", "@types/react", "@types/react-dom"],
      "groupName": "react"
    }
  ]
}
```

Write one rule like this for every framework of `Q-FRAMEWORK` and `Q-MODULE-FRAMEWORKS`, and one for
the design library of `Q-DESIGN-LIBRARY`.

## The user interface bundle

`packages/ui` builds the single-page application into `packages/ui/dist`. It is built with the
framework and the build tool from the interview. It loads the parts of the modules with the module
host of the repository, which calls `import()` for the files their manifests name, see
[module-loading.md](module-loading.md#self-contained-es-modules).

Two rules for the output come from the backend:

- `index.html` is the shell. It must not be cached, and it is served for every unknown path.
- Every other file lies below one prefix, `/assets/` by default. Where the files have to load
  without a login (`Q-HOSTING` is `in-front`), one rule then opens all of them, see
  [gui-api.md](gui-api.md#protection-and-login). Many build tools put their files into an `assets`
  folder by default. Where yours does not, configure the output path or the base path so that it
  does.

Before the bundle is built, `npm run check:texts` runs `scripts/check-texts.mjs`. It is part of
`prebuild`, so no build skips it. It reads the file of the default language (`Q-LANGUAGE-DEFAULT`)
and every other language file. If a file misses a key of the default language, the script names the
file and the key and ends with an error, so the build fails. The fallback to the default language at
run time stays, see [behaviour.md](behaviour.md#language-and-texts).

The lists keep their rules in the code of the bundle, and a few of them are easy to get wrong:

- `Q-MAX-LIST-ENTRIES` is one named constant in a file of its own, which every list reads.
- A request for a page goes into a stream of events or a queue, never into a reactive value that
  keeps only its latest value.
- A service or store that lives longer than a list has a clean-up step that the list calls when it
  closes, and it ends its old subscriptions before it starts new ones.

[behaviour.md](behaviour.md#paging-and-the-window-of-loaded-rows) says why, and which unit tests
prove it.

## The UI jar

A jar is a zip file with a `META-INF/MANIFEST.MF`. The UI jar holds the built files at the place
where the backend framework serves static files from its class path (`Q-BACKEND-FRAMEWORK`):

| Backend framework |   Place in the jar    | Served at |
|-------------------|-----------------------|-----------|
| Spring Boot       | `static/`             | `/`       |
| Quarkus           | `META-INF/resources/` | `/`       |

For Spring Boot:

```
static/index.html
static/assets/<the bundle>
META-INF/MANIFEST.MF
```

The file `static/assets/main-1234.js` is served at the URL `/assets/main-1234.js`. Spring Boot
also serves `META-INF/resources/` by default, but the runnable `container` jar sets
`spring.web.resources.static-locations` to `classpath:/static/` only, and so does the generated
backend, see [backend.md](backend.md#the-configuration). The shell is the file that
`business-cockpit.spa-default-file` names, `classpath:/static/index.html` in both. So for Spring Boot,
`static/` is the place that works for every cockpit.

There is no Quarkus variant of the cockpit backend yet. It comes later, and the generator is ready
for it: the UI jar then puts the files below `META-INF/resources/`. A Quarkus native build bakes
the static files into the native image when the image is built. So the UI jar must be a dependency
at that moment. A file added afterwards is never served.

`jars/build-jars.mjs` builds the jar with a zip library from npm, for example `fflate`. No Maven, no
Gradle and no JDK are needed for it. The version of the jar is the version in the root
`package.json`. The script also writes the pom of the jar, with the coordinates from `Q-UI-JAR`,
packaging `jar` and no dependencies. Gradle reads this pom as well.

## The types jar

The values of `ui-uri-type` are a convention between this user interface and its workflow modules.
VanillaBP knows no names for them and has no constant for them. So that a workflow module does not
have to type the string, there is a small jar with constants (`Q-TYPES-JAR`):

```java
package com.example.cockpit.ui;

/** The values of ui-uri-type this cockpit user interface understands. */
public final class UiUriTypes {

    /** The module's parts are ES modules named in bc-manifest.json, loaded with import(). */
    public static final String ES_MODULES = "ES_MODULES";

    /** The module has pages of its own; the cockpit opens them in a tab of its own. */
    public static final String EXTERNAL = "EXTERNAL";

    private UiUriTypes() {
    }

}
```

`EXTERNAL` is a name of this user interface like any other. It does not point to a constant of
VanillaBP, because there is none. The type decides how a row opens, not the form of its address,
see [module-loading.md](module-loading.md#which-data-finds-the-part).

A workflow module uses the constant in its configuration or its code. The types jar holds one class
and nothing else, so it fits every module:

```xml
<dependency>
  <groupId>com.example</groupId>
  <artifactId>business-cockpit-ui-types</artifactId>
  <version>1.4.0</version>
</dependency>
```

### Why the UI repository builds the types jar

The user interface decides which types it understands. So `ui-uri-types.json`, the TypeScript
constants and the Java class are one contract, and it belongs to the frontend: one commit changes
all three, and one version names them. Do not move the class into the backend or into a Java project
of its own. That would be one more project to release, and it would have to look up the list of the
right user interface first.

The jar is built for every answer of `Q-HOSTING` and of `Q-BACKEND`, because the workflow modules
need it in every case. The order of a release is short:

1. The cockpit, the backend of VanillaBP. Its jars carry the OpenAPI files of the GUI API.
2. The user interface, built with npm. It needs the OpenAPI files from the cockpit jars, see
   [gui-api.md](gui-api.md#generating-the-client). It publishes the npm packages, the UI jar and
   the types jar.
3. The backend, which takes the UI jar, and the workflow modules, which take the types jar and the
   module kit. Neither waits for the other.

### How the types jar is built without Java

The class file is written by a Node script, so the UI repository still needs no `javac`. That is
possible because the class holds string constants and nothing else. Copy these three files of this
skill into the folder `jars/` of the UI repository, and do not change them:

- [`java-constants.mjs`](../assets/jars/java-constants.mjs) writes a class with string constants, as
  source and as class file. The result was compared with the one of `javac` and loaded with
  `java -Xverify:all`. Never write such a script yourself.
- [`types-jar.mjs`](../assets/jars/types-jar.mjs) makes the files of the jar and of its sources jar
  from `ui-uri-types.json`.
- [`types-jar.test.mjs`](../assets/jars/types-jar.test.mjs) reads the constants back out of the class
  file, compares them with `ui-uri-types.json`, and proves that a name Java does not accept is
  refused. It needs no Java. Run it with the unit tests of the repository:
  `node --test jars/*.test.mjs`.

`jars/build-jars.mjs` zips the files. `pomOf` is the function that writes the pom of the UI jar too:

```js
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { zipSync } from 'fflate';
import { filesOfTypesJar } from './types-jar.mjs';

const { version } = JSON.parse(readFileSync('package.json', 'utf8'));
const uiUriTypes = JSON.parse(readFileSync('packages/bc-types/ui-uri-types.json', 'utf8'));
const { jar, sourcesJar } = filesOfTypesJar({ javaPackage: '<package of Q-TYPES-JAR>', uiUriTypes });

const baseName = `build/jars/<artifact id of Q-TYPES-JAR>-${version}`;
mkdirSync('build/jars', { recursive: true });
writeFileSync(`${baseName}.jar`, zipSync(jar));
writeFileSync(`${baseName}-sources.jar`, zipSync(sourcesJar));
writeFileSync(`${baseName}.pom`, pomOf('<group id of Q-TYPES-JAR>', '<artifact id of Q-TYPES-JAR>', version));
```

- The pom has the coordinates of `Q-TYPES-JAR`, packaging `jar` and no dependencies.
- The version is the one of the root `package.json`, as for the UI jar. So `1.4.0` of the types jar
  holds the values of `1.4.0` of the user interface.
- The sources jar holds the generated `UiUriTypes.java`, so an IDE shows the description of each
  value.
- `ui-uri-types.json` is the one source, see [types.md](types.md#data-from-the-gui-api). `build/` is
  in the `.gitignore`. Never commit the class or its source.
- The class needs Java 17 or newer. The comment in `java-constants.mjs` says why.

## Uploading the jars into the Maven repository

`jars/publish-jars.mjs` uploads the UI jar and the types jar with HTTP `PUT` into the Maven
repository from `Q-MAVEN-REPOSITORY`. Nexus, Artifactory, GitHub Packages and a plain WebDAV server
all take a `PUT` on the path a Maven repository uses. Maven and Gradle both read the jars from there:

```
<repository>/<group as path>/<artifactId>/<version>/<artifactId>-<version>.jar
<repository>/<group as path>/<artifactId>/<version>/<artifactId>-<version>.pom
<repository>/<group as path>/<artifactId>/<version>/<artifactId>-<version>-sources.jar
```

Only the types jar has the third file. The rules below hold for both jars.

For each file the script also uploads the checksums Maven and Gradle read, `.sha1` and
`.md5`, and `.sha256` and `.sha512` as well. The credentials come from the environment variables
named in the interview, never from a file in the repository.

So that a release of the backend and of a workflow module works, with Maven or with Gradle:

- The script uploads release versions only, like `1.4.0`. The Maven release plugin refuses a
  dependency with `-SNAPSHOT`. A Gradle release should not depend on one either, because a
  snapshot can change under the same version. A snapshot would also need time-stamped file names
  and its own `maven-metadata.xml`, which the script would have to write. A snapshot goes into the
  local Maven repository only, see
  [A snapshot goes into the local Maven repository](#a-snapshot-goes-into-the-local-maven-repository).
- A release version is uploaded once. Before the first upload the script asks with `HEAD` for both
  jars. If one is there, the script stops with a message. It never overwrites a release.
  So an upload that broke off after the first jar cannot be finished with the same version. Release
  the next patch version then.
- A build for trying something out gets a version of its own, for example `1.4.0-snapshot.7`. Only
  a version that ends in `-SNAPSHOT` is a snapshot, so Maven and Gradle treat `1.4.0-snapshot.7`
  like a release version. It never clashes with a real snapshot and is never overwritten, and it
  sorts before `1.4.0`. For npm it is a pre-release of `1.4.0`.
- The version of the npm packages and of both jars is the same, the one in the root `package.json`.
  `scripts/set-version.mjs` sets it in every workspace, see
  [One version, each package published on its own](#one-version-each-package-published-on-its-own).
- Nexus and Artifactory update the `maven-metadata.xml` of the artifact themselves after a `PUT`.
  A plain WebDAV server does not; there the script also writes that file. Check this with your
  repository once, before the first release.

The npm scripts call this: `npm run build:jars` and `npm run publish:jars`. `npm run publish:release`
of the npm workspaces runs next to it, with the same version. `build:jars`
and `publish:jars` handle both jars for every answer of `Q-HOSTING`. With `behind` or `in-front`
nobody takes the UI jar, but the workflow modules still take the types jar.

### A snapshot goes into the local Maven repository

The remote Maven repository never gets a snapshot. So Maven and Gradle find a snapshot of the jars
in the local Maven repository of the developer, the folder `.m2/repository` in the home directory. A
workflow module takes the types jar from there. With `Q-HOSTING` `embedded` and a `ui.version` such
as `1.4.0-SNAPSHOT`, the backend takes the UI jar from there. Nothing is copied from the UI
repository into another one.

`node jars/publish-jars.mjs --local` installs the jars there, and `npm run publish:snapshot` runs
it after the npm packages are published. It writes the files a `mvn install` would write, so the UI
repository needs no Maven:

```
~/.m2/repository/<group as path>/<artifactId>/maven-metadata-local.xml
~/.m2/repository/<group as path>/<artifactId>/1.4.0-SNAPSHOT/<artifactId>-1.4.0-SNAPSHOT.jar
~/.m2/repository/<group as path>/<artifactId>/1.4.0-SNAPSHOT/<artifactId>-1.4.0-SNAPSHOT.pom
~/.m2/repository/<group as path>/<artifactId>/1.4.0-SNAPSHOT/<artifactId>-1.4.0-SNAPSHOT-sources.jar
~/.m2/repository/<group as path>/<artifactId>/1.4.0-SNAPSHOT/maven-metadata-local.xml
~/.m2/repository/<group as path>/<artifactId>/1.4.0-SNAPSHOT/_remote.repositories
```

- Only the types jar has a sources jar.
- The version is the one of the root `package.json`, `1.4.0-SNAPSHOT`, without the counter of the
  npm packages. The backend names exactly this version in `ui.version`.
- The jars and the poms are the ones `npm run build:jars` built. A new install overwrites the files of
  the same snapshot, as `mvn install` does.
- The `maven-metadata-local.xml` in the folder of the version marks the snapshot as a local copy
  (`<localCopy>true</localCopy>`), with the time of the install in `lastUpdated` and one
  `snapshotVersion` for each of the files above. The `snapshotVersion` of the sources jar also has the
  `classifier` `sources`. The `maven-metadata-local.xml` in the folder of the artifact lists the
  versions. The script adds the version there and keeps the versions that are there already.
- `_remote.repositories` names each of these files with an empty repository id
  (`<artifactId>-1.4.0-SNAPSHOT.jar>=`). So Maven treats them as installed locally and never asks a
  remote repository for them.
- The option `--local` refuses a version that does not end in `-SNAPSHOT`. A release goes into the
  Maven repository of `Q-MAVEN-REPOSITORY`, never into the local one.

Maven reads the local Maven repository without any configuration. With Gradle, the build file of the
backend adds it for the group of `Q-UI-JAR` only, and only for as long as `ui.version` is a
snapshot. A workflow module does the same for the group of `Q-TYPES-JAR`:

```kotlin
repositories {
    mavenLocal { content { includeGroup("<group of Q-UI-JAR>") } }
}
```

With `Q-HOSTING` `behind` or `in-front`, the backend takes no UI jar, so the script installs only the
types jar into the local Maven repository.

## The nginx image

Some organisations do not put the user interface into the backend but deploy it on its own
(`Q-HOSTING` is `behind` or `in-front`, see
[hosting.md](hosting.md)). For them, `docker/Dockerfile` builds an
image based on the official `nginx` image. It copies `packages/ui/dist` into
`/usr/share/nginx/html` and the configuration into `/etc/nginx/templates/`.

### Behind the backend (`behind`)

The browser talks to the backend only, and the nginx serves files. Its configuration does one
thing: every path that is no file gets `index.html` (`try_files $uri $uri/ /index.html`), and
`index.html` is sent with `Cache-Control: no-cache`. It forwards nothing.

The backend passes on to the nginx what the cockpit does not know itself. The cockpit already
brings `spring-cloud-starter-gateway-server-webmvc` for its proxy under `/wm/`. One more route
goes to the nginx, for the path `/**`, in a handler mapping of its own that Spring MVC asks after
the controllers, see [backend.md](backend.md#the-route-to-the-user-interface). Then every path
of the cockpit (the GUI API, `/wm/`, the login) is answered by the cockpit first, and the security
of the backend covers the files of the user interface as well. The address of the nginx is a
configuration value of the backend. `business-cockpit.spa-default-file` is `none` then, because the
nginx answers an unknown path with `index.html`.

So far this way has only been built with the session or the token in a cookie.

### In front of the backend (`in-front`)

The address of the backend comes from an environment variable when the container starts. The
configuration does four things:

- Every path that is no file gets `index.html`
  (`try_files $uri $uri/ /index.html`). `index.html` is sent with `Cache-Control: no-cache`.
- nginx forwards to the backend whatever the backend answers: `/gui/api/`, `/wm/`,
  `/logout` and the paths of the login from `Q-LOGIN`, for example `/login`, `/oauth2/` and
  `/login/oauth2/`. So the browser sees one origin, and the session cookie travels with every
  request without CORS.
- `Host`, `X-Forwarded-For`, `X-Forwarded-Proto` and
  `X-Forwarded-Host` are passed on, so a login redirect of the backend points back to nginx.
- `/gui/api/v1/updates` is forwarded with `proxy_buffering off`,
  `proxy_http_version 1.1`, an empty `Connection` header and a long `proxy_read_timeout`, for
  example one hour. Otherwise nginx holds back the events or closes the stream.

```nginx
location /gui/api/v1/updates {
  proxy_pass ${BACKEND_URL};
  proxy_http_version 1.1;
  proxy_set_header Connection "";
  proxy_buffering off;
  proxy_cache off;
  proxy_read_timeout 1h;
}
```

The backend then needs no UI jar. It still has to trust the forwarded headers, in Spring Boot with
`server.forward-headers-strategy=framework` or `native`.

That setting is for the addresses of the cockpit itself. The workflow modules below `/wm/<id>/` get
`X-Forwarded-*` headers only when `spring.cloud.gateway.server.webmvc.trusted-proxies` is set. Set
it to the addresses of the nginx or the ingress only. Never set it to `.*`: then any client that
reaches the backend directly could send `X-Forwarded-Prefix: /wm/other-module`. The nginx must
overwrite what the browser sent, because its value comes first: it sets `X-Forwarded-Host` and
`X-Forwarded-Proto` to its own values, and removes the prefix with
`proxy_set_header X-Forwarded-Prefix "";`. A module knows its own id and never derives it from that
header. See
[backend.md](backend.md#behind-an-ingress-the-workflow-modules-below-wmid) and the wiki page
[Connecting a workflow module](https://github.com/vanillabp/business-cockpit/wiki/Connecting-a-workflow-module).

## Developing against the backend

Whatever `Q-HOSTING` says, a developer works on the user interface with the dev server of its
build tool (`Q-BUNDLER`), and with the real backend: its login, its GUI API, its proxy to the
workflow modules. The root `package.json` has the script `dev`, which starts the dev server of
`packages/ui`:

```json
"scripts": {
  "dev": "npm run dev --workspace packages/ui"
}
```

The dev server listens on a fixed port of `127.0.0.1` and refuses to start on another one (in Vite
`server.host: '127.0.0.1'` and `server.port` with `server.strictPort: true`), because the backend
names its address. Without `server.host`, Vite may listen on the IPv6 address `::1` only, and the
backend, which tries `127.0.0.1`, does not reach it, see
[rough-edges.md](rough-edges.md#the-jdk-client-and-the-vite-dev-server). It serves
the user interface at `/`, the same base path as the built bundle, and answers an unknown path with
`index.html`, as the nginx does. It forwards nothing itself.

The browser talks to the backend only, as in production with `behind`. The developer opens the
address of the backend, for example `http://localhost:8080`, never the one of the dev server. The
backend answers every path it knows itself and passes every other path to the dev server. With
`embedded` and `behind` the backend does that in its profile `ui-dev-server`, see
[backend.md](backend.md#the-route-to-the-user-interface). So the login, the cookie, the security
and the paths are the same as in production, and a change of a file shows in the browser at once.

The gateway of the backend forwards no WebSocket. So the hot reload of the dev server connects to
the port of the dev server directly, not through the backend: in Vite `server.hmr.clientPort` with
the port of the dev server. Where the build tool cannot be told so, the page has to be reloaded by
hand after a change, and the `README.md` says so.

With `in-front` there is no such profile: the dev server forwards the paths of the backend itself,
the same paths as the nginx image, see [In front of the backend](#in-front-of-the-backend-in-front),
and the developer opens the address of the dev server.

The `README.md` of the UI repository has a section "Developing against the backend". It names the
steps in this order: start the backend repository as its `README.md` says, with the profile
`ui-dev-server` added to `local`; run `npm run dev`; open the address of the backend and log in. It
names the port of the dev server and what to do when the hot reload does not reach the browser.

## The backend repository

The backend repository is the cockpit application of the organisation, built with the tool of
`Q-BUILD-TOOL`, Maven or Gradle. When the user wants it (`Q-BACKEND`), the skill creates it:

```
pom.xml                       with Maven: the versions, the dependencies, the plugins
settings.gradle.kts           with Gradle, instead of pom.xml: the name of the project
build.gradle.kts              with Gradle: the dependencies, the plugins
gradle.properties             with Gradle: the versions, ui.version among them
src/                          the cockpit application, the counterpart of the container module
docker-compose.yaml           MongoDB, Mailpit, Keycloak for an OIDC login, Kafka with Q-KAFKA
README.md                     how to start it, and the order of the builds
```

The application has the `business-cockpit` library, the main class, the controllers of the lists,
the security configuration of the login, the user directory and its configuration files.
[backend.md](backend.md) describes all of it.

When the repository exists already, read its build files (`pom.xml`, or `build.gradle.kts` or
`build.gradle`) for `Q-BUILD-TOOL` and `Q-BACKEND-FRAMEWORK`, and tell the user which dependency to
add. In both cases the application takes the UI jar as an ordinary dependency, when `Q-HOSTING` is
`embedded`. With Maven:

```xml
<dependency>
  <groupId>com.example.cockpit</groupId>
  <artifactId>business-cockpit-ui</artifactId>
  <version>${ui.version}</version>
  <scope>runtime</scope>
</dependency>
```

With Gradle, `ui.version` is a property in `gradle.properties`:

```kotlin
dependencies {
    runtimeOnly("com.example.cockpit:business-cockpit-ui:${property("ui.version")}")
}
```

A new version of the user interface is a new value of `ui.version`, in the `pom.xml` or in
`gradle.properties`, and the backend is released as usual.

Repacking a finished runnable jar, for example turning `container-without-ui` into `container` by
putting the files of the user interface into it, is not the way this skill takes. If somebody wants
it anyway, two rules apply, and neither is proven by a test yet:

- `Start-Class` in the manifest stays as it is. The main class has a different name in every
  project.
- The nested jars in `BOOT-INF/lib` stay stored without compression. Spring Boot reads them in
  place, and a compressed nested jar does not start.

## Testing without Java

The UI repository needs no Java, neither to build nor to test. Its end-to-end tests do not start the
cockpit backend. That backend takes the UI jar as a dependency, so it is built after the user
interface, and a test of the user interface that needed it would make the builds go round in a
circle. The tests run against simulators written in TypeScript instead. They are part of the npm
project, and Playwright starts them with `webServer`, next to the user interface. The test machine
needs Node.js and a browser, nothing else.

### The simulators

Several simulators turn up around a cockpit. This table is the one list of them; the other pages
point here.

| # |                     Simulator                     |  Language  |                     Where it lives                      |                                                                                                            What it is for                                                                                                             |
|---|---------------------------------------------------|------------|---------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 1 | the simulator of the UI repository                | TypeScript | `e2e/simulator/` of the UI repository                   | the end-to-end tests that prove the cockpit user interface does what it should; it answers `/gui/api/v1` for them                                                                                                                     |
| 2 | the simulator of the cockpit backend              | Java       | the tests of the backend repository                     | the integration tests that prove the backend does what it should, for example the login, see [backend.md](backend.md#the-integration-tests-of-the-backend)                                                                            |
| 3 | the same simulator as 1                           | TypeScript | `e2e/simulator/` of the UI repository                   | the end-to-end tests that prove the dev shells do what they should, which live in the same npm repository; for them it answers what a dev shell needs, the official GUI API below `/official-api/gui/api/v1` and `/dev-shell/user/**` |
| 4 | the dev shell simulator of VanillaBP              | Java       | `development/dev-shell-simulator` of `business-cockpit` | ready to use as the backend of a dev shell, see [dev-shell.md](dev-shell.md#the-dev-shell-simulator)                                                                                                                                  |
| 5 | the simulator in the backend of a workflow module | Java       | the backend of the workflow module                      | the integration tests of the module's backend, and the backend of the dev shell while somebody writes a form; it is built on the dev shell simulator (4), see [dev-shell.md](dev-shell.md#the-simulators-of-a-workflow-module)        |
| 6 | the simulator in the UI repository of a module    | TypeScript | the UI repository of the workflow module                | the end-to-end tests of the module's user interface                                                                                                                                                                                   |
| 7 | the simulator of the Business Cockpit             | Java       | the `business-cockpit` repository                       | the integration tests of the VanillaBP Business Cockpit itself; it is not part of a generated project                                                                                                                                 |

The skill generates 1 and 2; 3 is the same simulator as 1, because the cockpit user interface and
the dev shells live in the same npm repository. So no user interface needs Java to run its
end-to-end tests, neither the cockpit's nor a module's. The dev shell simulator (4) cannot serve the tests of the
cockpit user interface, because it comes from the backend, and the backend depends on the user
interface.

### The simulator of the UI repository

The simulator (1 and 3) stands in for the cockpit backend. It does not copy the whole behaviour of
the cockpit. It answers what the tests need, and it keeps its data in memory only, like the dev
shell simulator.

The browser of a test opens the address of the simulator, never the one of the dev server, as a
developer opens the backend and not the dev server, see
[Developing against the backend](#developing-against-the-backend). The simulator answers its own
paths and passes every other path to the dev server of `packages/ui`. So the user interface and
the GUI API share one origin, the login cookie travels along, and the user interface runs with
its default base path. The simulator answers:

- The GUI API under `/gui/api/v1`, with the update stream. It sends the events of the stream when
  a test changes its data. With `Q-COCKPIT-VERSION` 1.1 or later it also gives each user task and
  case a `rowHash`, sends `NoLongerVisible` when a test takes an entry away from a user, and ends
  a stream with `CLOSING` and the reason a test asks for (`LIVE-026` to `LIVE-029`). It then also
  stores the language of `PUT /app/current-user/language` per user (`I18N-009`), and with `Q-HISTORY` it
  answers the history of a user task and of a case, with several entries of the same millisecond and
  more than one page (`TF-046` to `TF-050`, `WP-016`, `WP-017`). The user
  interface reads the base path of the GUI API from its configuration, see
  [gui-api.md](gui-api.md#the-base-path-is-configuration), so it runs against this path as well as
  against any other.
- The login and the logout of the backend, with the paths of `Q-LOGIN`. The login path shows a
  page with one button per test user, which sets the login cookie and sends the browser back to
  the address it asked for. `/logout` deletes the cookie and sends the browser to the start page,
  as the provider does after its end of session. With `Q-HOSTING` `embedded` or `behind`, a page
  without the login cookie gets a redirect to the login path before any file of the user
  interface, and a request that does not ask for `text/html` gets 401, as in the backend. The
  address is kept, so the login ends on the same page (`AUTH-009`, `AUTH-010`, `AUTH-007`). Without
  a login, `GET /gui/api/v1/app/current-user` answers 401, as the backend does. An answer without a
  body, such as the one to giving a task back, carries `Content-Length: 0`, as the cockpit's does.
- The BPMS API under `/bpms/api/v1_1`, so a test can set up its data the way a workflow module
  does: register a module, report a case or a user task, then read the list. Every test, also a
  test of a dev shell, sets up its data through these calls over HTTP, never through a function of
  the simulator in the same process. The simulator checks each request the way the cockpit does,
  against `apis/bpms-api/openapi/v1_1.yaml` of `business-cockpit` at `Q-COCKPIT-VERSION`: it keeps
  a user task by its `userTaskId` and a case by its `workflowId`, it takes `id` as the id of the
  event, and it answers 400 to a report that misses a required field, for example `userTaskId`,
  `id` or `title`. The file is not complete there: cockpit 1.0.0 also refuses a registration of a
  module without `uri` (`POST /bpms/api/v1_1/workflow-module/{id}`) with 400, although the file
  marks only `id` as required. So the simulator requires `uri` as well, and the contract test
  checks it. A simulator that accepts more than the cockpit lets a wrong setup script pass,
  and the same script fails against the backend. A contract test of the simulator proves it: for
  every operation of the BPMS API file it sends one valid request and one without a required
  field, and expects the status codes the file names (`PKG-070`). No released jar holds
  `v1_1.yaml`: the artifact `bpms-api` ends at 0.4.5 on Maven Central. So
  `scripts/fetch-openapi.mjs` loads it as the raw file at the release tag,
  `https://raw.githubusercontent.com/vanillabp/business-cockpit/<version>/apis/bpms-api/openapi/v1_1.yaml`,
  next to the two files from the jars. It sends no token there.
- For the dev shells, the official GUI API below `/official-api/gui/api/v1` and the choice of a
  user below `/dev-shell/user/**`, the same calls the dev shell simulator of VanillaBP answers, see
  [dev-shell.md](dev-shell.md#the-dev-shell-simulator). This includes
  `GET /official-api/gui/api/v1/workflow-module`, which lists only the workflow modules the chosen
  user sees. As in the cockpit, a module which registered groups (`accessibleToGroups` in the body of
  `POST /bpms/api/v1_1/workflow-module/{id}`) is listed only for a user in one
  of them, and a module without groups, or with an empty list, for nobody. The start page of the dev shell needs it
  (`DS-024`). Without a chosen user,
  `GET /official-api/gui/api/v1/app/current-user` answers 401, as the cockpit does. The
  simulator of VanillaBP does the same in the releases after 1.0.0, see
  [dev-shell.md](dev-shell.md#the-dev-shell-simulator). Each simulated system has a prefix of its
  own, and below it is the path of the original.
- Every path of the GUI API that the user interface, the module host, the three test modules and
  the blueprints call, below `/gui/api/v1` and below `/official-api/gui/api/v1`. The blueprints
  ask, for example, `GET /workflow-module/{id}`. Read their frontends to find these calls, see
  [where-to-look.md](where-to-look.md). A call the simulator does not answer shows up first
  against the running cockpit, at the end of the plan (`PKG-070`).
- The test users. One user per group of `Q-VISIBLE-GROUPS` and `Q-SUB-LISTS`, one user in no
  group, who sees no module that names groups, and the users of each blueprint application of
  [How you know it is done](../SKILL.md#how-you-know-it-is-done), with the ids and groups of its
  `docker/dev-shell-simulator.yaml`. The header button of a blueprint, for example, answers only
  to a member of the group named there. Several applications name the same user id with other
  groups, for example `jane`. All blueprints report to the one cockpit, so such a user gets the
  groups of every application together. The end-to-end tests, the dev shells and
  `keycloak/realm.json` of the backend use the same users, see
  [backend.md](backend.md#the-docker-composeyaml) (`PKG-071`, `BE-036`). The simulator answers a
  person with the `display` and `displayShort` the user directory of the backend gives. With the
  Keycloak directory of the cockpit, `displayShort` of Jane Doe is `Doe, J.`, not `Jane`. In the
  same way, `GET /app/info` answers the titles of the backend's `application.yaml`. Otherwise a test
  that names a person or the title passes against the simulator only.
- The built parts of the three test modules, below `/wm/react-module/`, `/wm/vue-module/` and
  `/wm/angular-module/`, the way the cockpit forwards to a module. Like the cockpit, it serves
  them only to a request with the login cookie (`EXT-061`).
- The built modules of the conformance test of the VanillaBP kit, see
  [A module built against the kit loads in your cockpit](conformance-test.md).
  The kit made them for that test, so they check exactly the contract of the kit. Three of them
  have the same module ids as the three test modules, so the conformance test starts the simulator
  with them in place of the test modules. The fourth, `second-angular-module`, is the Angular
  example built a second time. It has no test module, so the simulator serves it next to the
  others, below `/wm/second-angular-module/`.
- With pictures of persons (`Q-AVATARS`), the endpoint of the pictures below `/person-pictures/`,
  named in `person-picture-uri` of `GET /app/info`: a picture for one test user, 404 for another,
  and a slow answer or an error for a third, so the tests see the initials as placeholder in every
  case, see [behaviour.md](behaviour.md#pictures-of-persons).

It serves no other module.

It takes the types of its answers from the same OpenAPI files the user interface generates its
client from, so both sides speak the same API.

### The three test modules

The three test modules belong to the UI repository, in `e2e/modules/`. One is written in React,
one in Vue and one in Angular, against the module kit of the repository. These three frameworks are
fixed, whatever `Q-MODULE-FRAMEWORKS` says: the cockpit has to load modules of every framework, so
its tests need all three. Each module takes the newest release of its framework, the one npm tags
`latest` (`npm view react dist-tags`), not the version of `Q-FRAMEWORK` or `Q-MODULE-FRAMEWORKS`.
This holds for the test module in the framework of the cockpit as well. With Vue 3.5 as
`Q-FRAMEWORK`, the cockpit stays on Vue 3.5 when a newer Vue comes, and the Vue test module takes
the newest Vue release. The two answers do not contradict each other: `Q-FRAMEWORK` sets the version of
the cockpit, and the test module proves that a module on the newest release loads in it. Each test
module is a workspace with exact versions of its own, so npm installs both releases side by side,
the other one in the `node_modules` of the test module.
The conformance test of the kit does not use them; it uses the kit's own modules.

The Angular test module is built ahead of time with the Angular CLI (`ng build`), as
[module-loading.md](module-loading.md#angular-entries-with-the-angular-cli) describes. Real Angular
modules are built that way, so the test module is too: not compiled in the browser at runtime
(JIT), and not with an esbuild build of your own (`PKG-065`).

They differ in what they bring, for example in their columns, so a list shows mixed rows. Together
they cover every extension point the interview chose: `Header`, `Pages`, the areas of
`Q-TASK-PAGE-AREAS` and `Q-WORKFLOW-PAGE-AREAS` and every other one of `Q-EXTENSION-POINTS`. These
parts fit this one cockpit and are often not part of the blueprints, because the blueprints hold
what fits most organisations. So the end-to-end tests of this repository test them, not the
blueprints.

Each dev shell runs only the test module of its own framework, see
[The dev shell libraries](#the-dev-shell-libraries). So each test module on its own needs what the
tests of its dev shell try: a page with at least two areas whose parts send each other a message,
a dialog it opens, a toast it asks for, a header button, and a case page that asks for the user
tasks of its case. A test module may bring such a part for a process of its own, so the parts the
cockpit tests use stay as they are.

## The types library

`<scope>/bc-types` holds the data, the types and the names of the contract. It has no
dependencies and no peer dependencies, and it has no runtime code beyond constants. It holds:

- the data of the GUI API as TypeScript interfaces, generated from the OpenAPI files,
- the interfaces a part of a workflow module gets from the cockpit: `BcUserTask` and `BcWorkflow`,
  the data plus the functions the cockpit offers on them, such as `claim` or `getUserTasks`, the
  types of the other functions, such as `ShowNotificationFunction` and `OpenDialogFunction`, and
  the properties a web component gets. A module needs them to know which data it gets and which
  functions of the cockpit it may call,
- the types of the extension points, the manifest and the event protocol,
- every constant: the entries and the names of their functions, the areas, the `ui-uri-type`
  values with `ui-uri-types.json`, the names of the events and actions of the event protocol, its
  error codes, and the names of the theme tokens.

The code behind the functions, for example `toBcUserTask`, is in the module kit.
[types.md](types.md) lists what goes into the types library.

A workflow module does not install it directly. It gets everything of it through the module kit.
The types jar is built from its `ui-uri-types.json`, see [The types jar](#the-types-jar).

It is published to the npm registry from the interview (`Q-NPM-SCOPE`). Its version follows the
version of the user interface, because both sides of a contract change together.

## The module kit

`<scope>/bc-module-kit` is what a workflow module installs to build its parts. It is the cockpit's
own copy of the VanillaBP kit `@vanillabp/bc-module-kit`: the same names and the same behaviour,
written from this description and not taken from the source of the VanillaBP kit, see
[Why the cockpit has its own module kit and host](#why-the-cockpit-has-its-own-module-kit-and-host).
Its one dependency is `<scope>/bc-types`, with the version of the workspace: the range over its
snapshots, or the exact version in a release, see
[How the workspaces depend on each other](#how-the-workspaces-depend-on-each-other). It has no peer
dependencies, and it depends on no loading library.

It holds the runtime code a module needs: `defineBcElement`, `elementPrefix` and
`createElementNames` for the names of the web components, the module's side of the event protocol,
the functions of the manifest, and the script `bc-check-entries` a module runs in its build. It exports the types and constants of the types library again, so a module imports
everything from the kit. [types.md](types.md#the-module-kit) lists what goes into it.

It covers everything the VanillaBP kit exports, with the same names and the same behaviour, and adds
the extension points and areas of this cockpit. It ships no host.

## The module host

`<scope>/bc-module-host` is the cockpit's own copy of the VanillaBP host
`@vanillabp/bc-module-host`. It depends on `<scope>/bc-module-kit` and on nothing else, and it has
no framework. It holds the registry of modules, the central loader, the three steps ask, load and
draw, and the cockpit's side of the event protocol, see [module-loading.md](module-loading.md#one-registry-and-one-loader).
It checks the names of the web components with `elementPrefix` of the module kit, and it reads the
manifest of a module again to notice a new build, see
[module-loading.md](module-loading.md#a-new-build-of-a-module). The
entries and the areas of this cockpit are its defaults, so a caller does not have to name them.

It has two users:

- The user interface. It loads every part of a module through this package, so the cockpit has one
  loader, and the rules of loading are written once. The framework code of the user interface wraps
  it, for example in a service or a hook.
- The tests of a workflow module of the organisation. They load the module's built parts the way
  the cockpit does, without a running cockpit. The blueprints do the same with the VanillaBP host.

The dev shells do not use it. They import the components of a module directly, so the dev server
can swap them, see [dev-shell.md](dev-shell.md#the-entry-point). They still draw each component in
a host element with a shadow root, as the cockpit does, see [dev-shell.md](dev-shell.md#the-rule).

## The theme library

`<scope>/bc-theme` holds the look of the cockpit from `Q-THEME`: the colours, the fonts, the logo
and the spacing, also the colours of a new, changed and removed row, the grey of an ended row and
the lighter text of a suspended row. It ships them as a CSS file that sets the custom properties on
the root, under the names the types library exports (`Q-THEME-TOKENS`), and as plain values for
code that needs them. The same CSS file holds the base
styles of the page: the font, the colour and the margins of `<html>` and `<body>`, and the
`@font-face` rules of the fonts. It has no framework, and no dependencies apart from the design
system of `Q-DESIGN-SYSTEM`.

Where `Q-DESIGN-SYSTEM` names a package, for example design tokens on npm, a CSS file or a theme of
the design library, `bc-theme` depends on that package in the version the user named. It maps the
values of the package onto the names of the types library and takes the fonts from it as well. So
the cockpit follows a new version of the design system when the dependency is raised, and nobody
copies colours by hand. A value the design system does not have comes from `Q-THEME`. Where the
design system is a style guide or a Figma library, the values are written into `bc-theme`, and a
comment names the source and its version, so the next change knows where to look.

The user interface and every dev shell depend on it. So a colour changes in one place, and the
dev shells look like the cockpit without a copy of the theme. It is published with the dev shells,
because they need it.

## The dev shell libraries

`<scope>/bc-dev-shell-<framework>` is generated once for every framework the workflow modules use
(`Q-MODULE-FRAMEWORKS`). It has the framework as a peer dependency and `<scope>/bc-module-kit` and
`<scope>/bc-theme` as dependencies. It takes `BcUserTask`, `BcWorkflow` and the other types from
the module kit, the same as the module it runs. Its entry point is the framework's natural form: a
`bootstrapDevShell` function for React, an application config plus bootstrap for Angular, a
component or plugin for Vue. [dev-shell.md](dev-shell.md) describes what it must do. A module
hands it pages it needs only while it is developed through the option `devShellPages`, see
[dev-shell.md](dev-shell.md#pages-of-the-dev-shell), so nobody changes the package for a module and
publishes it again.

The tests of the Angular dev shell start a small Angular application with the dev shell in it. Build
that application ahead of time with the Angular CLI (`ng build`) as well, like the Angular test
module, not JIT and not with esbuild (`PKG-065`).

The test application of each dev shell runs the test module of its framework from
`e2e/modules`, imported from its source files, so the tests of a dev shell and the tests of the
cockpit see the same parts.

The Angular dev shell needs Angular 22 or newer, with `^22.0.0` as its peer range. Older versions
do not write the styles of a component into the shadow root of the part, so a part would look
different in the dev shell than in the cockpit, see
[rough-edges.md](rough-edges.md#angular-in-a-shadow-root). Angular 22 needs TypeScript 6.0. That
version wants two things from every package: an explicit `rootDir` in its `tsconfig.json`, and a
declaration for a stylesheet the code only imports, `declare module '*.css';` in a `css.d.ts`.

The Angular test module takes the newest Angular release, and that may be newer than the Angular of
the dev shell. Two versions of Angular in one page do not work: a component compiled against the
one cannot be created by the other. When the two versions differ, the test application maps
`@angular/*` to the Angular of the dev shell package with `paths` in its `tsconfig.json`, and turns
off `prebundle` of `ng serve`, so the dev server does not bundle a second Angular for the dev shell
package. With the same version, npm installs one Angular and the test application needs no `paths`.

Two choices of the dev shells are fixed, so they are no question:

- A module developer starts an Angular dev shell with the dev server of the Angular CLI,
  `ng serve`. Its application builder brings the dev server and the hot reload of templates and
  styles. Do not add a Vite plugin for Angular or a dev server of your own.
- A dev shell package is published as built JavaScript with its type declarations. The Vue dev
  shell ships no `.vue` file, so a module does not have to compile the files of the package. Its
  own source may use single-file components, compiled when the package is built, or render
  functions with `h()`. Both are fine.

The theme of the cockpit (`Q-THEME`) comes from `<scope>/bc-theme` into the base pages of every dev
shell. A user task or a case page must look exactly the same in the dev shell as in the cockpit,
with the same styles and the same elements around each part, see
[dev-shell.md](dev-shell.md#the-rule).

## What the project keeps beside the code

- `INTERVIEW.md`, the answers with their question ids.
- `CHECKLIST.md`, the reference checklist plus the customer's items, see
  [`../SKILL.md`](../SKILL.md#phase-2-generate).
- `plan/`, the plan of the work in stories, with the questions that came up and the defaults taken,
  see [working-in-stories.md](working-in-stories.md#the-files-of-the-plan).
- A `README.md` that says how to build, how to publish, with `npm run publish:snapshot`,
  `npm run publish:release` and `npm run publish:jars` and where they publish to, that
  `npm run publish:snapshot` also installs the types jar of the snapshot into the local Maven
  repository, and with `embedded` the UI jar, the order of a release and why the types jar is built
  here, see [Why the UI repository builds the types jar](#why-the-ui-repository-builds-the-types-jar),
  the flow on one machine with the
  local registry, see [The local registry](#the-local-registry), how to run against a cockpit, how to
  develop against the backend with the dev server, see
  [Developing against the backend](#developing-against-the-backend), how to run the nginx image and
  how to run the end-to-end tests.
- The texts of the user interface in separate files, one per language, see
  [behaviour.md](behaviour.md#language-and-texts).

The backend repository keeps its own `README.md`, see [backend.md](backend.md#the-readme).
