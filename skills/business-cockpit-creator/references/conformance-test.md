# A module built against the kit loads in your cockpit

*Part of the description in [`../SKILL.md`](../SKILL.md).*

The VanillaBP kit `@vanillabp/bc-module-kit` is the minimum every cockpit keeps, see
[types.md](types.md#the-vanillabp-kit-is-the-minimum). Its repository
`vanillabp/business-cockpit-module-kit` has four conformance modules, one in React, one in Vue and
two in Angular, and a browser test for them. The second Angular module, `second-angular-module`, is
the Angular example built a second time with another module id. It brings its own copy of Angular.
Release `1.0.0` of the kit, the npm tag `latest` today, has only the first three. The fourth module
and the part of the test with two Angular modules come with the next release. So the setup script
reads which modules the folder `dist/conformance/wm` holds, and registers each of them. The test
refuses a module id it does not know, so `BC_USER_TASK_PAGES` names exactly these modules.
The kit made these modules for this test, so they check exactly the criteria of its contract. The
slice `conformance` of the plan builds them and runs this test in a story of its own, see
[The fixed list of slices](working-in-stories.md#the-fixed-list-of-slices). Run that
test as an end-to-end test of the UI repository, against the TypeScript simulator, see
[project.md](project.md#the-simulators) (`EXT-040`). It passes for a cockpit
with areas and for one without, because the conformance modules offer both.

1. Take the kit's repository at the version your module kit covers. Each release has a tag which
   is the version itself, without a `v`, for example `1.0.0`:

   ```bash
   git clone --branch <version> https://github.com/vanillabp/business-cockpit-module-kit.git
   ```

   A snapshot such as `1.0.1-snapshot.3` has no tag. npm names the commit it was built from:

   ```bash
   npm view @vanillabp/bc-module-kit@<version> gitHead
   git clone https://github.com/vanillabp/business-cockpit-module-kit.git
   git -C business-cockpit-module-kit checkout <gitHead>
   ```

   Run `npm ci`,
   `npm run build:examples` and `npm run build:conformance`. This writes the folder
   `dist/conformance`, which works on its own: the built modules below `wm/react-module/`,
   `wm/vue-module/`, `wm/angular-module/` and `wm/second-angular-module/`, a small web server
   `serve.mjs`, the test
   `cockpit.test.js` and a `package.json` with its one dependency, `playwright`.
2. Start the TypeScript simulator with these modules. It serves them itself, below
   `/wm/react-module/`, `/wm/vue-module/`, `/wm/angular-module/` and `/wm/second-angular-module/`,
   the way the cockpit forwards to a module. The three test modules of the UI repository have the
   ids of the first three, so for this test the simulator serves the conformance modules in their
   place. `second-angular-module` has no test module, and the simulator serves it next to them, see
   [project.md](project.md#the-simulator-of-the-ui-repository). `serve.mjs`
   is not needed then.
3. Register the four modules at the simulator, the way a workflow module registers itself at the
   cockpit: one `POST /bpms/api/v1_1/workflow-module/{id}` per module, with the id `react-module`,
   `vue-module`, `angular-module` or `second-angular-module` and the address of the module below
   the simulator as `uri`. Give it `accessibleToGroups` the test user has.
4. Create one user task per module with `POST /bpms/api/v1_1/usertask/created`: the module's id as
   `workflowModuleId`, `bpmnProcessId` `TaxiRide`, `taskDefinition` `confirmRide`, the ES module
   value of `Q-UI-URI-TYPE` (by default `ES_MODULES`) as `uiUriType` and `/bc-manifest.json` as
   `uiUriPath`, plus the other fields `UserTaskCreatedEvent` requires: `id`, the id of this event,
   `userTaskId`, the id of the user task, `timestamp`, and a `title`, a text per language such as
   `{ "en": "Confirm ride" }`. The cockpit's BPMS API answers 400 to a report without one of them,
   and so does the simulator (`PKG-070`). Make the
   test user a candidate. When claiming is hard (`Q-CLAIM`), make the test user the assignee as
   well: the test fills in the form before it claims, and the barrier over the page of an unclaimed
   task would take every click. Write both steps into a setup
   script of the end-to-end tests, so they run again for every test run. The script registers all
   modules of `dist/conformance/wm` and creates one user task for each, also for
   `second-angular-module` when the release has it. The simulator keeps the data in memory only.
5. Run the test with the address of your user interface and the path of the page of each user task.
   Against the simulator, the address is the one of the simulator, never the one of the dev server,
   because the browser of a test always opens the simulator, see
   [project.md](project.md#the-simulator-of-the-ui-repository):

   ```bash
   BC_COCKPIT_URL=http://127.0.0.1:8079 \
   BC_USER_TASK_PAGES="react-module=/tasks/4711 vue-module=/tasks/4712 angular-module=/tasks/4713" \
   BC_STORAGE_STATE=e2e/.auth/user.json \
   node --test cockpit.test.js
   ```

   `BC_STORAGE_STATE` names a file with a logged-in session, as Playwright's `storageState` writes
   it. The test always needs it, because the modules below `/wm/` load only with the login of the
   cockpit (`EXT-061`).

The same steps work against a running cockpit backend, with the credentials it asks for on the BPMS
API and `serve.mjs` as the server of the modules. Do that once more in
[How you know it is done](../SKILL.md#how-you-know-it-is-done).

The test opens each page and works with the form the way a user does. It finds the form in an open
shadow root, fills in a comment, claims the task and opens a dialog. A failure means that your
cockpit breaks the minimum. A blueprint built against the kit would then fail in your cockpit too.
Fix the cockpit, not the test.

Then the test shows the two Angular modules in one page. It opens the page of `angular-module`.
From there it moves to the page of `second-angular-module` with `history.pushState` and a
`popstate` event, the way the router of a single page application moves. Then it goes back with
the back button of the browser. Your user interface has to follow both steps without loading the
page again, as the routers of Angular, React and Vue do, see
[behaviour.md](behaviour.md#the-screens). The test checks that the page was not loaded
again, and that the forms of both modules still work while two copies of Angular run side by side.
Without the pages of both `angular-module` and `second-angular-module` in `BC_USER_TASK_PAGES`,
the test skips this part. So always give it the page of every module the release has.

One failure is not the cockpit's. `userTask.title` is a text per language (`Translatable`), in the
GUI API, in the kit's types and in your types library. A part that draws it as if it were a string
fails, in React with error #31. Do not hand the parts a plain string to make such a part work: the
part is wrong. Take the kit's repository at the version of the npm tag `latest`: its example forms
draw the title in the language of the user. Older pre-releases drew the object, and their React
conformance module failed against a running cockpit backend.
