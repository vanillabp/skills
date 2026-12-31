# Where the user interface runs

*Part of the description in [`../SKILL.md`](../SKILL.md).*

There are three ways. Ask which one in the interview (`Q-HOSTING`); the default is `embedded`.

1. **`embedded`: inside the backend.** The backend takes the UI jar as a dependency and serves its
   files, as
   [How your user interface gets into the cockpit](../SKILL.md#how-your-user-interface-gets-into-the-cockpit)
   describes. One application, one deployment, and the backend's security covers
   everything. This is the default.
2. **`behind`: in an nginx of its own, behind the backend.** The user interface has its own release
   cycle and runs in the nginx image of the UI repository. The browser talks to the backend only. The
   backend has one more route in its Spring Cloud Gateway (the cockpit already uses
   `spring-cloud-starter-gateway-server-webmvc` for `/wm/`): `/**` to the nginx, asked only after
   the controllers and the other routes. So every path the cockpit knows is answered by the cockpit, and only what
   it does not know reaches the nginx. The backend's security covers the user interface as well, just
   as in `embedded`. This way has been built so far only with the session or the token in a cookie.
3. **`in-front`: in an nginx in front of the backend.** The nginx serves the user interface and
   forwards the GUI API, the workflow modules and the login to the backend, so the browser still sees
   one origin, see [project.md](project.md#in-front-of-the-backend-in-front). This way is only
   worth it when the user interface has to load before the login. Today almost every login goes
   through OIDC or OAuth2, a redirect to another site. Loading the user interface before that
   redirect only delays what the user sees. It is needed when the user interface sends the token in
   the `Authorization` header instead of a cookie. Then the user interface itself handles the token,
   so it has to load first.

Propose `embedded`. Propose `behind` when the user interface needs its own deployment. Propose
`in-front` only for a token in the `Authorization` header.

The library brings no login. How a user logs in is decided by the backend application, in its
security chains (`Q-LOGIN-KIND`). A backend the skill creates logs the user in at an OIDC provider,
by default the Keycloak of its `docker-compose.yaml`, or with a login form, see
[backend.md](backend.md#the-login). The runnable `container` jar is an example
that runs out of the box. It logs the user in by OIDC at the simulator of the `business-cockpit`
repository, with a local user directory, and by basic authentication in its profile `basic-auth`.
See
[Security](https://github.com/vanillabp/business-cockpit/wiki/Security) and
[rough-edges.md](rough-edges.md#what-needs-a-newer-cockpit).

What your user interface needs from the backend application:

- Whether the login or the user interface comes first depends on `Q-HOSTING`. With `embedded` and
  `behind` the login comes first. A browser without a login gets the login of the backend before any
  file of the user interface, for example the redirect to an OIDC provider. Loading the user
  interface first would only delay that redirect. With `in-front` the single-page application loads
  first, because it may have to handle the token itself. Then its static files, its shell
  `index.html` and the two endpoints `GET /gui/api/v1/app/info` and
  `GET /gui/api/v1/app/current-user` stay open.
- In every variant the user interface logs in again when needed. When any call
  answers 401, `current-user` included, or `current-user` answers 200 without a body, it sends the
  browser to the login of the backend. That happens when a session ends while the page is open.
- `business-cockpit.spa-default-file` names the shell, by default `classpath:/static/index.html`. Every
  path that no controller and no file answers gets this file instead of an error. That is what
  makes a link into the middle of your application work.
