# The backend repository

*Part of the description in [`../SKILL.md`](../SKILL.md).*

The cockpit backend is a Spring Boot application of the organisation. It depends on the library
`io.vanillabp.businesscockpit:business-cockpit`, which brings the services, the persistence, the
GUI API, the proxy to the workflow modules, the BPMS API the workflow modules report to, and the
notifications. The library has no main class, no login and no list controllers. Only the
application knows who may log in and who sees what, so the application writes those parts.

When the user wants it (`Q-BACKEND`), the skill creates this repository from the interview. It
writes what the library leaves to the application, and nothing more. When the organisation keeps a
backend of its own, the skill does not touch it. It tells the user which dependency to add, see
[project.md](project.md#the-backend-repository).

Read the `container` module of the `business-cockpit` repository at the cockpit version of the
interview (`Q-COCKPIT-VERSION`) before you generate. It is the runnable application of the cockpit,
and it is the worked example of everything below. The wiki says the same for a reader:
[Building a custom Business Cockpit](https://github.com/vanillabp/business-cockpit/wiki/Building-a-custom-Business-Cockpit)
and [Security](https://github.com/vanillabp/business-cockpit/wiki/Security). The test application
`container/src/test/java/io/vanillabp/derived/cockpit/DerivedCockpitApplication.java` is the
shortest complete application there is: it lives outside the packages of the library, so nothing
of the library reaches it by the component scan, exactly like the application you generate.

1. [Spring Boot only](#spring-boot-only)
2. [The layout](#the-layout)
3. [The pom.xml](#the-pomxml)
4. [With Gradle](#with-gradle)
5. [The application](#the-application)
6. [The controllers of the lists](#the-controllers-of-the-lists)
7. [The login](#the-login)
8. [When a browser goes away](#when-a-browser-goes-away)
9. [The BPMS API](#the-bpms-api)
10. [The user directory](#the-user-directory)
11. [The pictures of persons](#the-pictures-of-persons)
12. [The configuration](#the-configuration)
13. [Operations](#operations)
14. [The docker-compose.yaml](#the-docker-composeyaml)
15. [Quiet test output](#quiet-test-output)
16. [The test that starts the application](#the-test-that-starts-the-application)
17. [The integration tests of the backend](#the-integration-tests-of-the-backend)
18. [The README](#the-readme)

## Spring Boot only

The cockpit backend exists for Spring Boot only. The library is a Spring MVC application on virtual
threads. The Quarkus code in the `business-cockpit` repository belongs to the extension of a
workflow module, not to the cockpit. So the skill creates a Spring Boot backend and asks no question
about the framework. `Q-BACKEND-FRAMEWORK` is Spring Boot whenever the skill creates the backend.

## The layout

```
pom.xml                         the versions, the cockpit's BOM, business-cockpit, the UI jar, the
                                optional starters
src/main/java/<package>/
  CockpitApplication.java       the main class
  lists/                        one controller per list of Q-LIST-CONTROLLERS, and the
                                one of the workflow modules
  security/                     the two security chains, userDetailsProvider and, for
                                Q-LOGIN-KIND oidc, the logout at the provider
  web/                          the advice for a client that went away
  users/                        the two mappers, and the user directory for configuration
  userinterface/                the route to the dev server or the nginx of the user interface
src/main/resources/config/
  application.yaml              what every environment shares
  application-local.yaml        the values for docker-compose.yaml
  application-ui-dev-server.yaml  the address of the dev server of the user interface
src/test/java/<package>/        the test that starts the application, the integration tests
                                and the simulator they use
docker-compose.yaml             MongoDB, Mailpit, Keycloak for Q-LOGIN-KIND oidc, Kafka for Q-KAFKA
keycloak/
  realm.json                    the realm Keycloak imports at the start, for Q-LOGIN-KIND oidc
README.md                       how to start it, and the order of the builds
```

This is the layout with Maven. With Gradle (`Q-BUILD-TOOL`) the build files differ and everything
else stays the same, see [With Gradle](#with-gradle).

The repository is one project, the counterpart of `container`. It has no modules and needs no parent
of its own. The jar with the `ui-uri-type` constants for the workflow modules is not built here but in
the UI repository, because the user interface decides which values exist, see
[project.md](project.md#why-the-ui-repository-builds-the-types-jar). `<package>` is the Java package
of `Q-BACKEND-COORDINATES`.

## The pom.xml

The application chooses its Spring Boot itself, and the cockpit names the versions of its own
artifacts. So the `pom.xml` imports two BOMs in its `dependencyManagement`. The first is
`org.springframework.boot:spring-boot-dependencies`, in the version the cockpit is built with: the
version of `spring-boot-dependencies` in the root `pom.xml` of the `business-cockpit` repository at
the tag of `Q-COCKPIT-VERSION`, in the property `spring-boot.version`. The second is the cockpit's
BOM, `io.vanillabp.businesscockpit:business-cockpit-bom`, with the version of `Q-COCKPIT-VERSION`
in the property `business-cockpit.version`. A newer Spring Boot needs a third BOM, see
[A newer Spring Boot](#a-newer-spring-boot).

```xml
<dependency>
  <groupId>org.springframework.boot</groupId>
  <artifactId>spring-boot-dependencies</artifactId>
  <version>${spring-boot.version}</version>
  <type>pom</type>
  <scope>import</scope>
</dependency>
<dependency>
  <groupId>io.vanillabp.businesscockpit</groupId>
  <artifactId>business-cockpit-bom</artifactId>
  <version>${business-cockpit.version}</version>
  <type>pom</type>
  <scope>import</scope>
</dependency>
```

The cockpit's BOM brings `io.vanillabp:vanillabp-bom`, `mongodb-changesets` and the cockpit's own
artifacts, among them `business-cockpit` and `bpms-protobuf-api`. It imports no BOM of Spring. So
the dependencies name all of them and the Spring Boot starters without a version. With the Spring Boot
of the cockpit, do not import `spring-cloud-dependencies`: the library's proxy under `/wm/` is
`spring-cloud-starter-gateway-server-webmvc`, and the library brings it in the version it is built
with. Neither the BOM nor the library brings OpenFeign or OkHttp. An application that uses them for
clients of its own names them, with their versions, in its own POM.

Pin `spring-boot-maven-plugin` to `${spring-boot.version}`, because a BOM gives no plugin a
version and no `spring-boot-starter-parent` does either. The `pom.xml` also sets the Java version of
`Q-JAVA-VERSION` and, with `embedded`, the property `ui.version`, the version of the UI jar.

The library depends on `com.phactum.mongodb:mongodb-changesets`, and the BOM pins the version the
cockpit is built with. Its releases and its snapshots both come from Maven Central, so neither asks
for credentials. A release of the cockpit names a release of the changesets. A snapshot of the
cockpit may name a snapshot of the changesets, and the BOM itself is then a snapshot too. Both come
from the snapshot repository of Maven Central
(`https://central.sonatype.com/repository/maven-snapshots/`), and the `pom.xml` names that
repository only for as long as `Q-COCKPIT-VERSION` is a snapshot. Propose a release version in
`Q-COCKPIT-VERSION`.

### A newer Spring Boot

The backend may take a newer Spring Boot than the one the cockpit is built with. Then Spring Cloud
has to move too. The proxy of the library is the gateway of Spring Cloud, and Spring Cloud checks
the version of Spring Boot at the start. Cockpit 1.0.0 is built with Spring Boot 4.1.3 and brings
the train 2025.1, which accepts Spring Boot 4.0 and 4.1 only. On Spring Boot 4.2 the start ends
with `CompatibilityNotMetException`. So the `pom.xml` imports `spring-cloud-dependencies` as well,
directly after `spring-boot-dependencies`, in the train built for that Spring Boot (`BE-047`). For 4.2
that is 2026.0:

```xml
<dependency>
  <groupId>org.springframework.cloud</groupId>
  <artifactId>spring-cloud-dependencies</artifactId>
  <version>${spring-cloud.version}</version>
  <type>pom</type>
  <scope>import</scope>
</dependency>
```

With Gradle, `org.springframework.cloud:spring-cloud-dependencies` comes in as one more
`platform(...)`. The two versions move together with every minor version of Spring Boot. Cockpit
1.0.0 was tried with Spring Boot 4.2.1 and Spring Cloud 2026.0.1, with Maven only.

## With Gradle

When `Q-BUILD-TOOL` is Gradle, the repository is one project as well and follows the same rules.
Only the build files differ. The skill writes them in the Kotlin DSL and commits the Gradle wrapper,
so a build agent needs a JDK and nothing else:

```
settings.gradle.kts             the name of the project
build.gradle.kts                the group, the version, the Java version, business-cockpit, the
                                UI jar, the optional starters
gradle.properties               business-cockpit.version and ui.version
gradlew, gradle/wrapper/        the Gradle wrapper
```

What [The pom.xml](#the-pomxml) says for Maven looks like this with Gradle:

- The Spring Boot BOM and the cockpit's BOM come in as platforms, and the dependencies then name no
  version:

  ```kotlin
  val cockpitVersion = property("business-cockpit.version")
  implementation(platform(org.springframework.boot.gradle.plugin.SpringBootPlugin.BOM_COORDINATES))
  implementation(platform("io.vanillabp.businesscockpit:business-cockpit-bom:$cockpitVersion"))
  ```
- Do not apply the plugin `io.spring.dependency-management`. The platform above brings the Spring
  Boot BOM already, and one way to the same versions is enough.
- The plugin `org.springframework.boot` gets the version of
  `spring-boot-dependencies` in the root `pom.xml` of the `business-cockpit` repository at the tag
  of `Q-COCKPIT-VERSION`. `BOM_COORDINATES` names the BOM in the version of the plugin.
- The Java version of `Q-JAVA-VERSION` is a toolchain:
  `java { toolchain { languageVersion = JavaLanguageVersion.of(25) } }`.
- The snapshot repository of Maven Central is in `repositories` only for as long as
  `Q-COCKPIT-VERSION` is a snapshot.
- With `embedded`, `mavenLocal()` is in `repositories`, limited to the group of
  `Q-UI-JAR`, only for as long as `ui.version` is a snapshot, see
  [project.md](project.md#a-snapshot-goes-into-the-local-maven-repository).

Where this page names the `pom.xml`, take the `build.gradle.kts`. `./gradlew build` builds the
repository, and `./gradlew bootRun` starts the application.

## The application

The application depends on:

- `io.vanillabp.businesscockpit:business-cockpit`, without a version, from the BOM,
- the UI jar of `Q-UI-JAR` in the version `ui.version`, with scope `runtime`, when `Q-HOSTING` is
  `embedded`. A snapshot version comes from the local Maven repository, where
  `npm run publish:snapshot` of the UI repository installs it, see
  [project.md](project.md#a-snapshot-goes-into-the-local-maven-repository),
- `spring-boot-starter-security-oauth2-client` when `Q-LOGIN-KIND` is `oidc`. The older name
  `spring-boot-starter-oauth2-client` is deprecated,
- `spring-kafka` and `io.vanillabp.businesscockpit:bpms-protobuf-api`, without a version, when
  `Q-KAFKA` is yes. The library marks both optional.
- `spring-boot-starter-mail` when `Q-MAIL` is yes. The library marks it optional.
- `spring-boot-starter-actuator`, for the health of the application and the endpoint of the user
  directory, see [Operations](#operations).
- for the test, `spring-boot-starter-test`, the MongoDB module of Testcontainers and
  `io.vanillabp:test-utils` with scope `test` and without a version. The cockpit's BOM brings it
  through `vanillabp-bom`. See [Quiet test output](#quiet-test-output).

The main class says nothing about the cockpit. The library's auto-configurations do the rest,
because the dependency is there:

```java
package com.example.cockpit;

@SpringBootApplication
public class CockpitApplication {

    public static void main(final String... args) {
        SpringApplication.run(CockpitApplication.class, args);
    }

}
```

Its package must not lie inside `io.vanillabp.cockpit`. There the component scan would pick up
classes of the library on top of the auto-configurations. The deprecated base class
`io.vanillabp.cockpit.BusinessCockpitApplication` is empty, and the generated application never
extends it.

The library switches on `@EnableWebSecurity`, `@EnableMethodSecurity(securedEnabled = true)`,
`@EnableAsync` and `@EnableScheduling` for the whole application, and says so in the log on every
start. The generated application keeps them. The BPMS API needs method security, and the
notifications and the live updates need scheduling.

## The controllers of the lists

The library shapes the answers of the GUI API, and it leaves open which user tasks, cases and
modules go into them. Three abstract classes hold the shape:
`AbstractUserTaskListGuiApiController`, `AbstractWorkflowListGuiApiController` and
`AbstractWorkflowModulesGuiApiController`. A subclass answers one question, who may see what, with a
visibility. That visibility then holds for the list, the search, the page of a single row and every
action on it. Without a controller a list stays empty, because nothing answers it.

The skill writes one controller per list of `Q-LIST-CONTROLLERS`, and always the controller of the
workflow modules. That one is no list on a screen and no answer of the interview: the module loader
of the user interface asks it which modules the user may load, and without it no module part
loads. The default of the lists follows the screens of the interview:

|      Controller      |            Path            |              Abstract class               |                          Visibility                          |             Generated when             |
|----------------------|----------------------------|-------------------------------------------|--------------------------------------------------------------|----------------------------------------|
| task list            | `/gui/api/v1`              | `AbstractUserTaskListGuiApiController`    | `UserTaskVisibility.everythingTheUserMayWorkOn(currentUser)` | always, it serves `/tasks`             |
| the user's own tasks | `/gui/api/v1/current-user` | `AbstractUserTaskListGuiApiController`    | `UserTaskVisibility.onlyWhatIsTheUsersOwn(currentUser)`      | always, it serves `/my-tasks`          |
| tasks of the roles   | `/gui/api/v1/user-roles`   | `AbstractUserTaskListGuiApiController`    | `UserTaskVisibility.whatTheUsersGroupsMayTake(currentUser)`  | `Q-SUB-LISTS` has sub-lists by role    |
| case list            | `/gui/api/v1`              | `AbstractWorkflowListGuiApiController`    | `WorkflowVisibility.workflowsAddressedTo(currentUser)`       | always                                 |
| workflow modules     | `/gui/api/v1`              | `AbstractWorkflowModulesGuiApiController` | `WorkflowModuleVisibility.modulesAddressedTo(currentUser)`   | always, not asked; the loader needs it |

```java
@RestController
@RequestMapping(path = "/gui/api/v1")
public class TaskListController extends AbstractUserTaskListGuiApiController {

    @Override
    protected UserTaskVisibility userTasksVisibleTo(final UserDetails currentUser) {
        return UserTaskVisibility.everythingTheUserMayWorkOn(currentUser);
    }

}
```

The user interface asks the path of the list it shows, see
[gui-api.md](gui-api.md#the-endpoints). A path that no controller answers is a list the
user interface must not offer. So the screens of the interview and the controllers agree, and the
checklist proves it (`BE-004`).

The visibilities are the ready-made views the cockpit ships. Each one can also be built by hand,
for example for a sub-list narrowed to some task types. Write that into the controller of that
list, and write the rule into its Javadoc. The rule the shipped views apply is described in the
wiki under [Who sees which user task](https://github.com/vanillabp/business-cockpit/wiki/Security#who-sees-which-user-task).

`userTasksVisibleTo` and `workflowsVisibleTo` answer from the user alone (`BE-041`). From cockpit 1.1 on
the cockpit also calls them when an update stream opens, so the stream knows what each list may show.
That request is not one of the list. A controller that needs a request parameter or a header there is
left out with one warning in the log, and with several instances its browser misses new and changed
rows. A cockpit 1.0 asks them for the requests of the list only.

## The login

The library brings no login. The application writes the security filter chain of the GUI API as a
bean named `guiHttpSecurity`, with `@Order(99)`. The class
`container/src/main/java/io/vanillabp/cockpit/security/GuiSecurityConfiguration.java` is the
template. Every chain keeps five things, whatever the login is:

1. Four matchers of `io.vanillabp.cockpit.config.web.WebSecurityConfiguration` stay
   `permitAll`: `appInfoRequestMatcher`, `currentUserRequestMatcher`, `assetsRequestMatcher` and
   `staticRequestMatcher`. They are asked for before anybody is logged in. Keep
   `currentUserRequestMatcher` as it is, and do not open `/gui/api/v1/app/current-user/**`: the
   user settings below it need a login. The proxy to the workflow modules under `/wm/**` is not
   open. It needs the login of the cockpit, and a workflow module still protects its own endpoints
   too (`EXT-061`). Without a login it answers 401, never a redirect to the provider, because the
   user interface loads the files of a module with `fetch` and `import()`, and neither can follow
   that redirect.
2. `PassiveJwtSecurityFilter` reads the token from the cookie on every later request.
3. `JwtRenewalFilter` comes right behind it, with `updatesRequestMatcher`, so a login does not end
   after `business-cockpit.jwt.cookie.expires-duration` while somebody works.
4. `JwtSecurityContextRepository` is the place the login is written to. So every login ends in the
   same cookie, `bc` by default.
5. Every request of the dispatcher types `ASYNC`, `ERROR` and `INCLUDE` is let through, with
   `dispatcherTypeMatchers(DispatcherType.ASYNC, DispatcherType.ERROR, DispatcherType.INCLUDE).permitAll()`
   as the first rule. The reason is in [When a browser goes away](#when-a-browser-goes-away) (`BE-033`).

`anyRequest()` is `authenticated()`. CSRF protection, CORS and the anonymous login of Spring Security
stay off, as in `container`. Only the chain with a login form asks for a CSRF token, and only for the
login itself, see [A login form](#a-login-form). For every other request the
cookie is the only credential, so what keeps another site from using it is this: every GUI endpoint
which changes something is PATCH, PUT or DELETE with a JSON body, which a browser sends to another
site only after a CORS preflight the cockpit does not answer, and the cookie is `SameSite=Lax` by
default, so a browser leaves it out of a request another site starts in the background. Keep both:
do not add a GUI endpoint which changes something on GET or on a form POST, and do not set
`business-cockpit.jwt.cookie.same-site: none`. A workflow module behind `/wm/**` keeps the same rule
for its own endpoints.

The chain differs only in how the user logs in (`Q-LOGIN-KIND`).

### OIDC, the default

The user logs in at an OpenID Connect provider, by default the Keycloak of `docker-compose.yaml`.
Spring Security's `oauth2Login` handles the redirect. A post processor of its filter sets the
`JwtSecurityContextRepository`, so the login ends in the cockpit's cookie. The chain sends PKCE,
although the client has a secret:

```java
final var authorizationRequests = new DefaultOAuth2AuthorizationRequestResolver(
    clientRegistrationRepository,
    OAuth2AuthorizationRequestRedirectFilter.DEFAULT_AUTHORIZATION_REQUEST_BASE_URI);
authorizationRequests.setAuthorizationRequestCustomizer(
    OAuth2AuthorizationRequestCustomizers.withPkce());

// the page to open after the login, in a cookie and not in the HTTP session; only a page counts, so
// a request of the user interface to the GUI API does not take its place
final var acceptsHtml = new MediaTypeRequestMatcher(MediaType.TEXT_HTML);
acceptsHtml.setIgnoredMediaTypes(Set.of(MediaType.ALL));
final var pageToOpen = new CookieRequestCache();
pageToOpen.setRequestMatcher(new AndRequestMatcher(
    pathPattern(HttpMethod.GET, "/**"),
    new NegatedRequestMatcher(new OrRequestMatcher(
        pathPattern("/gui/api/**"), pathPattern("/bpms/api/**"), workflowModulesProxyRequestMatcher)),
    acceptsHtml));

// keeps the ID token for the logout at the provider; Spring Security does not hand the request cache
// to a success handler of the application
final var afterTheLogin = new KeepTheIdTokenForTheLogout();
afterTheLogin.setRequestCache(pageToOpen);

http
    .csrf(AbstractHttpConfigurer::disable)
    .cors(AbstractHttpConfigurer::disable)
    .anonymous(AbstractHttpConfigurer::disable)
    // only for a cockpit 1.0: a page of a module below /wm/ may be shown in a frame of the cockpit
    .headers(headers -> headers
        .frameOptions(HeadersConfigurer.FrameOptionsConfig::sameOrigin))
    .authorizeHttpRequests(requests -> requests
        // a later dispatch of a request that was checked already, see "When a browser goes away"
        .dispatcherTypeMatchers(DispatcherType.ASYNC, DispatcherType.ERROR, DispatcherType.INCLUDE)
        .permitAll()
        .requestMatchers(appInfoRequestMatcher, currentUserRequestMatcher, assetsRequestMatcher,
            staticRequestMatcher)
        .permitAll()
        // the actuator is for operations: its own chain with an order below 99 takes
        // /actuator/** first, see "Operations"; this rule refuses whatever it leaves
        .requestMatchers(pathPattern("/actuator/**"))
        .denyAll()
        .anyRequest()
        .authenticated())
    // the GUI API answers 401 instead of a redirect to the provider, so the user interface
    // notices a lost login and sends the whole browser to the login. It comes before
    // oauth2Login, so it is asked first
    .exceptionHandling(exceptions -> exceptions
        .defaultAuthenticationEntryPointFor(
            new HttpStatusEntryPoint(HttpStatus.UNAUTHORIZED),
            new OrRequestMatcher(
                PathPatternRequestMatcher.withDefaults().matcher("/gui/api/**"),
                workflowModulesProxyRequestMatcher)))
    .requestCache(cache -> cache.requestCache(pageToOpen))
    .oauth2Login(login -> login
        .authorizationEndpoint(endpoint -> endpoint
            .authorizationRequestResolver(authorizationRequests)
            // the provider may send the browser back to another instance
            .authorizationRequestRepository(new KeepTheLoginInProgressInACookie(properties.getJwt())))
        .successHandler(afterTheLogin)
        .withObjectPostProcessor(new ObjectPostProcessor<OAuth2LoginAuthenticationFilter>() {
          @Override
          public <O extends OAuth2LoginAuthenticationFilter> O postProcess(final O filter) {
            filter.setSecurityContextRepository(jwtSecurityContextRepository);
            return filter;
          }
        }))
    .logout(logout -> logout
        .logoutUrl("/logout")
        // from cockpit 1.1 on, see "A logout ends the update streams"
        .addLogoutHandler(closeUpdateStreamsAtLogout)
        .logoutSuccessHandler(new LogoutAtTheProvider(properties.getJwt(), clientRegistrationRepository)))
    .addFilterAfter(new PassiveJwtSecurityFilter(properties.getJwt(), jwtMapper),
        BasicAuthenticationFilter.class)
    .addFilterAfter(new JwtRenewalFilter(properties.getJwt(), jwtMapper, updatesRequestMatcher),
        PassiveJwtSecurityFilter.class);
```

A module may show a page of its own in a frame, a viewer for PDF files for example, and allow it with
`X-Frame-Options: SAMEORIGIN`. Spring Security replaces this header of the module by its own value, and
that is `DENY` by default. The frame then stays empty, and only the console of the browser says why. So
the chain sets `sameOrigin` (`BE-042`). Another site still cannot frame the cockpit. This holds for a
cockpit 1.0. From 1.1 on the value of the module stays as it is, and the chain needs no `headers` line
for it.

Turn the anonymous login of Spring Security off, as the chain of `container` does. Then a request
without a login has no authentication at all, and `GET /gui/api/v1/app/current-user` answers 401,
like every other path of the GUI API that needs a user. With the anonymous login on it would answer
200 without a body. The matchers with `permitAll` do not need the anonymous login: they let a request
through without asking who sends it. What the user interface makes of the answer is in
[gui-api.md](gui-api.md#protection-and-login).

The cockpit's token names the user but carries no groups. The groups come from the user directory
on every request, see [The user directory](#the-user-directory). So do not write a
`GrantedAuthoritiesMapper` for the groups of the provider's token: they never reach the cockpit's
token. The id of the user is the name of the login, the claim set as `user-name-attribute` of the
provider, `preferred_username` by default (`Q-OIDC-PROVIDER`). It becomes the subject of the
cockpit's token, and the directory must know the user by it. The provider is configured with the usual Spring Boot keys
below `spring.security.oauth2.client.registration.<id>` and `.provider.<id>`, the client secret
from an environment variable. The login paths are Spring Security's: `/oauth2/authorization/<id>` and
`/login/oauth2/code/<id>`. They go into `Q-LOGIN`.

Do not write `oauth2Login(login -> login.securityContextRepository(..))`. It has no effect: while
Spring Security builds the chain, it replaces that repository with the one of the whole chain,
which keeps the login in the HTTP session. The login then seems to work in the browser, but no
cookie is written, and a workflow module behind the proxy gets no user. The post processor runs
after that replacement. PKCE is needed because Spring Authorization Server asks every client for
it, and Spring Security adds it on its own only for a client without a secret.

A request of the GUI API without a login answers 401, not a redirect. A `fetch` would follow the
redirect to the provider and fail there. With a 401 the user interface sends the whole browser to
the login, see [gui-api.md](gui-api.md#staying-logged-in).

The module `container` of the `business-cockpit` repository has this chain, in
`GuiSecurityConfiguration`, and a test which logs in at a provider played by a test server,
`ALoginAtAnOpenIdConnectProviderTest`. Its logout ends the session at the provider as well, with
the classes `KeepTheIdTokenForTheLogout` and `LogoutAtTheProvider`, the way
[Logging out at the provider](#logging-out-at-the-provider) describes. Write the
integration test of the login of the generated backend first anyway (`BE-007`), before anything
builds on it. It is one of the
[integration tests of the backend](#the-integration-tests-of-the-backend).

### A login that ends at another instance

Between the redirect to the provider and the way back, Spring Security keeps the login in progress in
the HTTP session: the `state`, the `nonce` and the PKCE verifier. That session lives in one instance.
With several instances the provider can send the browser back to another one, and the login ends at
`/login?error`. So the chain keeps the login in progress in a cookie (`BE-039`).

Copy the class `KeepTheLoginInProgressInACookie` from the module `container` of cockpit 1.1,
[here](https://github.com/vanillabp/business-cockpit/blob/main/container/src/main/java/io/vanillabp/cockpit/security/KeepTheLoginInProgressInACookie.java),
into the package of the application, and copy its test `ALoginInProgressTravelsInACookieTest`. The class
uses nothing that library 1.0 does not have. Do not write a shorter one. These parts matter:

- The cookie `bc-login` is encrypted, not only signed, because it holds the PKCE verifier. Its key is
  derived from `business-cockpit.jwt.hmacSHA256-base64` with a label of its own.
- It is `HttpOnly` and `SameSite=Lax`. With `Strict` the browser would not send it when it comes back
  from the provider. Its path is `/login/oauth2/code`, so the proxy never passes it on to a workflow
  module.
- It lives ten minutes, and the way back removes it.
- When a login cannot be finished, the log says why. `/login?error` alone tells nobody.

The `CookieRequestCache` keeps the page the user wanted to open. Set its matcher as above. Without it,
a request of the GUI API can be the last one before the login, and the user lands on JSON.

### A logout ends the update streams

From cockpit 1.1 on the library brings the bean `CloseUpdateStreamsAtLogout`. Take it as a parameter of
`guiHttpSecurity` and add it with `addLogoutHandler`, in the chain with `oauth2Login` and in the one with
`formLogin` (`BE-040`). Without it the streams of the user go on until their token expires. It reads the
user from the login cookie, because `LogoutFilter` runs before `PassiveJwtSecurityFilter`. A cockpit 1.0
does not have the bean, so leave the line and the parameter out there.

### Logging out at the provider

`/logout` has to end the login at the provider as well, not only the cookie of the cockpit. The
provider keeps a session of its own. Without its end, the next request after the logout goes to the
provider, the provider sees its session and sends the user back logged in, without a question. To
the user the logout then does nothing that a reload does not undo (`AUTH-007`).

So the generated backend uses the RP-initiated logout of OpenID Connect: after the logout the
browser goes to the `end_session_endpoint` of the provider, with three parameters:

- `id_token_hint`, the ID token the provider gave at the login. It tells the provider whose session
  ends, so it asks no question.
- `client_id`, the client of `Q-OIDC-PROVIDER`.
- `post_logout_redirect_uri`, the start page of the cockpit. The provider sends the browser back
  there, and because the session there has ended, the start page asks for a new login.

The cockpit keeps nothing of the provider after the login, so the application keeps the ID token
itself, in a cookie of its own (`BE-032`). The cookie is `HttpOnly` and has the path `/logout`, so
the browser sends it with the logout only. Spring Security's
`OidcClientInitiatedLogoutSuccessHandler` does not help here: it takes the ID token from the login
of the request, and the login of the cockpit is its own token from the cookie, not the login of the
provider.

```java
/** Keeps the ID token of the provider in a cookie of its own, for the logout at the provider. */
class KeepTheIdTokenForTheLogout extends SavedRequestAwareAuthenticationSuccessHandler {

  static final String ID_TOKEN_COOKIE = "bc-id-token";

  @Override
  public void onAuthenticationSuccess(final HttpServletRequest request,
      final HttpServletResponse response, final Authentication authentication)
      throws ServletException, IOException {
    if (authentication.getPrincipal() instanceof OidcUser user) {
      final var cookie = ResponseCookie.from(ID_TOKEN_COOKIE, user.getIdToken().getTokenValue())
          .httpOnly(true)
          .secure(request.isSecure())
          .sameSite("Lax")
          .path("/logout")
          .build();
      response.addHeader(HttpHeaders.SET_COOKIE, cookie.toString());
    }
    super.onAuthenticationSuccess(request, response, authentication);
  }

}

/** Ends the login in the cockpit, and at the provider when it offers an end of session. */
class LogoutAtTheProvider implements LogoutSuccessHandler {

  private final JwtProperties jwtProperties;

  private final ClientRegistrationRepository clientRegistrations;

  LogoutAtTheProvider(final JwtProperties jwtProperties,
      final ClientRegistrationRepository clientRegistrations) {
    this.jwtProperties = jwtProperties;
    this.clientRegistrations = clientRegistrations;
  }

  @Override
  public void onLogoutSuccess(final HttpServletRequest request,
      final HttpServletResponse response, final Authentication authentication) throws IOException {
    JwtSecurityContextRepository.clearCookie(jwtProperties, response);
    final var idToken = WebUtils.getCookie(request, KeepTheIdTokenForTheLogout.ID_TOKEN_COOKIE);
    response.addHeader(HttpHeaders.SET_COOKIE, ResponseCookie
        .from(KeepTheIdTokenForTheLogout.ID_TOKEN_COOKIE, "").path("/logout").maxAge(0).build()
        .toString());

    final var startPage = ServletUriComponentsBuilder.fromContextPath(request).path("/")
        .toUriString();
    final var provider = clientRegistrations.findByRegistrationId("keycloak");
    final var endOfSession = provider.getProviderDetails().getConfigurationMetadata()
        .get("end_session_endpoint");
    if (endOfSession == null) {
      response.sendRedirect(startPage);
      return;
    }
    response.sendRedirect(UriComponentsBuilder.fromUriString(endOfSession.toString())
        .queryParamIfPresent("id_token_hint", Optional.ofNullable(idToken).map(Cookie::getValue))
        .queryParam("client_id", provider.getClientId())
        .queryParam("post_logout_redirect_uri", startPage)
        .encode()
        .toUriString());
  }

}
```

This handler and `ShowTheSignedOutPage` below call `clearCookie` without the request. That
compiles against every cockpit from `1.0.0` on, and the cookie of the logout is secure only if
`business-cockpit.jwt.cookie.secure` says so. A newer cockpit also has
`clearCookie(JwtProperties, HttpServletRequest, HttpServletResponse)`, and its own login cookie is
then secure for every request over HTTPS, even without the key. If the cockpit of
`Q-COCKPIT-VERSION` has this overload, call it with the request in both handlers. Then the cookie
of the logout is secure on the same terms as the cookie of the login. Look at the class
`JwtSecurityContextRepository` in the jar to tell.

Use the registration id of `Q-OIDC-PROVIDER` in place of `keycloak`. Spring reads
`end_session_endpoint` from the discovery document of the provider, so configure the provider with
`issuer-uri`. Without it the metadata is empty, and the logout ends the login in the cockpit only.
The ID token has often expired when the user logs out. That is fine: the specification of the
RP-initiated logout asks the provider to accept an expired ID token as the hint. Without the cookie,
for example after a login from before this logout handler, the provider asks the user whether to log
out, and that is fine as well.

The provider sends the browser back only to an address it knows. So `keycloak/realm.json` names the
start page of the cockpit as a post-logout redirect URI of the client, see
[The docker-compose.yaml](#the-docker-composeyaml). A real provider needs the address of the real
cockpit there.

All of this holds for the default answer of `Q-LOGOUT`, `provider`. Some organisations do not want
the logout of the cockpit to end the session at the provider. The provider may serve many
applications with one session, for example Entra ID, and its end signs the user out of all of them.
For them the interview answers `cockpit` or `none`:

- With `cockpit`, the logout handler deletes the cookie of the cockpit and keeps the session at the
  provider. It does not redirect to the start page: the provider still knows the user, so the start
  page would log the user in again at once, and the logout would seem to do nothing. Instead it
  answers with a small HTML page of its own: the user is signed out of the cockpit, and a link leads
  to the start page to sign in again (`AUTH-011`). The page needs no login and loads nothing of the
  user interface. The application keeps no ID token, so `KeepTheIdTokenForTheLogout` is left out.
- With `none`, the menu has no logout entry (`AUTH-012`), and `/logout` works as with `cockpit`.

For `cockpit` and `none`, two lines of the chain above change. The line
`.successHandler(afterTheLogin)` goes away together with the variable, so `oauth2Login` keeps its own
success handler, which gets the request cache of the chain by itself. The logout gets the handler
below:

```java
.logout(logout -> logout
    .logoutUrl("/logout")
    .addLogoutHandler(closeUpdateStreamsAtLogout)
    .logoutSuccessHandler(new ShowTheSignedOutPage(properties.getJwt())))
```

```java
/** Ends the login in the cockpit only and says so; the provider keeps its session. */
class ShowTheSignedOutPage implements LogoutSuccessHandler {

  private final JwtProperties jwtProperties;

  ShowTheSignedOutPage(final JwtProperties jwtProperties) {
    this.jwtProperties = jwtProperties;
  }

  @Override
  public void onLogoutSuccess(final HttpServletRequest request,
      final HttpServletResponse response, final Authentication authentication) throws IOException {
    JwtSecurityContextRepository.clearCookie(jwtProperties, response);
    final var startPage = ServletUriComponentsBuilder.fromContextPath(request).path("/")
        .toUriString();
    response.setStatus(HttpServletResponse.SC_OK);
    response.setContentType(MediaType.TEXT_HTML_VALUE);
    response.setCharacterEncoding(StandardCharsets.UTF_8.name());
    response.getWriter().write("""
        <!DOCTYPE html>
        <html lang="en">
        <head><meta charset="utf-8"><title>Signed out</title></head>
        <body>
        <p>You are signed out of the Business Cockpit.</p>
        <p><a href="%s">Sign in again</a></p>
        </body>
        </html>
        """.formatted(HtmlUtils.htmlEscape(startPage)));
  }

}
```

The page needs no rule in `authorizeHttpRequests`: Spring Security's `LogoutFilter` answers
`/logout` before the chain asks for a login. With CSRF turned off, as in this chain, it takes a
`GET` as well, so the plain link of the menu works. Write the page in the language of
`Q-LANGUAGE-DEFAULT`, the language the user interface starts in (`I18N-002`). The language the user
chose is stored at the cockpit, but the handler does not know the user: `LogoutFilter` runs before
`PassiveJwtSecurityFilter` has read the cookie of the cockpit. A browser which logged in before the
answer changed from `provider` may still hold the cookie `bc-id-token`. It does no harm: nothing
reads it, and it ends with the browser session.

### A login form

The user logs in with a form of the backend. Spring Security's `formLogin` takes the place of
`oauth2Login`. The `JwtSecurityContextRepository` comes the same way, with a post processor of
`UsernamePasswordAuthenticationFilter`, because `formLogin`'s own `securityContextRepository` is
replaced like the one of `oauth2Login`. The users and their passwords come from
the user directory, see [The user directory](#the-user-directory). The login paths are `/login` and
`/logout`. The logout handler of the template, `JwtLogoutSuccessHandler`, is enough here, because
the login lives in the cookie of the cockpit only.

The cockpit proves this login with `ALoginWithAFormTest` in the module `container` of
[vanillabp/business-cockpit](https://github.com/vanillabp/business-cockpit/blob/main/container/src/test/java/io/vanillabp/derived/cockpit/ALoginWithAFormTest.java).
Build the chain as that test does, with one difference. The test has no rule for the dispatcher
types. The chain here starts with that rule, like the chain with `oauth2Login` above and for the same
reason. The rule is tried with `oauth2Login` only:

```java
@Bean
@Order(99)
public SecurityFilterChain guiHttpSecurity(
        final HttpSecurity http,
        final ApplicationProperties properties,
        final JwtSecurityContextRepository jwtSecurityContextRepository,
        final JwtMapper<? extends JwtAuthenticationToken> jwtMapper,
        // from cockpit 1.1 on
        final CloseUpdateStreamsAtLogout closeUpdateStreamsAtLogout,
        final AuthenticationManager persons) throws Exception {

    final var logoutSuccess = new JwtLogoutSuccessHandler(properties.getJwt());
    logoutSuccess.setDefaultTargetUrl("/");

    // only the login needs a token, see below
    final var submitOfTheForm = pathPattern(HttpMethod.POST, "/login");
    // a form which is too old: back to the start page, which shows a new form if nobody is logged in
    final AccessDeniedHandler backToTheStartPage = (request, response, refused) -> response
        .sendRedirect(request.getContextPath() + "/");

    return http
        .csrf(csrf -> csrf
            .csrfTokenRepository(new CookieCsrfTokenRepository())
            .requireCsrfProtectionMatcher(submitOfTheForm))
        .cors(AbstractHttpConfigurer::disable)
        .anonymous(AbstractHttpConfigurer::disable)
        // only for a cockpit 1.0: a page of a module below /wm/ may be shown in a frame of the cockpit
        .headers(headers -> headers
            .frameOptions(HeadersConfigurer.FrameOptionsConfig::sameOrigin))
        .authorizeHttpRequests(requests -> requests
            // a later dispatch of a request that was checked already, see "When a browser goes away"
            .dispatcherTypeMatchers(DispatcherType.ASYNC, DispatcherType.ERROR, DispatcherType.INCLUDE)
            .permitAll()
            .requestMatchers(appInfoRequestMatcher, currentUserRequestMatcher, assetsRequestMatcher,
                staticRequestMatcher)
            .permitAll()
            .requestMatchers(pathPattern("/actuator/**"))
            .denyAll()
            .anyRequest()
            .authenticated())
        .authenticationManager(persons)
        // the GUI API answers 401 instead of a redirect to the form, so a user interface
        // notices a lost login. It comes before formLogin, so it is asked first
        .exceptionHandling(exceptions -> exceptions
            .defaultAuthenticationEntryPointFor(
                new HttpStatusEntryPoint(HttpStatus.UNAUTHORIZED),
                new OrRequestMatcher(pathPattern("/gui/api/**"), workflowModulesProxyRequestMatcher))
            // not defaultAccessDeniedHandlerFor(..): a single one of these would answer every request
            .accessDeniedHandler(new RequestMatcherDelegatingAccessDeniedHandler(
                new LinkedHashMap<>(Map.of(submitOfTheForm, backToTheStartPage)),
                new AccessDeniedHandlerImpl())))
        // formLogin's own securityContextRepository would be replaced by the repository of the
        // whole chain, which keeps the login in the HTTP session. A post processor runs after that
        .formLogin(login -> login
            .withObjectPostProcessor(new ObjectPostProcessor<UsernamePasswordAuthenticationFilter>() {
                @Override
                public <O extends UsernamePasswordAuthenticationFilter> O postProcess(final O filter) {
                    filter.setSecurityContextRepository(jwtSecurityContextRepository);
                    return filter;
                }
            }))
        .logout(logout -> logout
            // with CSRF protection in the chain, logoutUrl(..) takes a POST only, and the menu links here
            .logoutRequestMatcher(pathPattern("/logout"))
            .addLogoutHandler(closeUpdateStreamsAtLogout)
            .logoutSuccessHandler(logoutSuccess))
        .addFilterAfter(new PassiveJwtSecurityFilter(properties.getJwt(), jwtMapper),
            UsernamePasswordAuthenticationFilter.class)
        .addFilterAfter(new JwtRenewalFilter(properties.getJwt(), jwtMapper, updatesRequestMatcher),
            PassiveJwtSecurityFilter.class)
        .build();
}
```

The request matchers are the static fields of `WebSecurityConfiguration` of the library.
`persons` checks the name and the password against the user directory; the test builds it as a
`ProviderManager` with a `DaoAuthenticationProvider` over the users of `UserDirectoryService`.
The 401 entry point is registered before `formLogin`, so the GUI API and `/wm/**` get a 401 and
only the browser's other requests are sent to the form.

The login is the one request with a token against CSRF (cross-site request forgery: another site makes
the browser of a user send a request). The login needs no cookie, so `SameSite` does not protect it.
Without a token, another site could log the browser in with an account of its own, and the user would
work in that account without noticing. The form of Spring Security carries the token in a hidden
field, and the chain refuses a login without it (`BE-046`). Four details matter:

- `CookieCsrfTokenRepository` keeps the token in the cookie `XSRF-TOKEN`. Do not leave it out: Spring
  Security then keeps the token in the HTTP session, which lives in one instance, and a login which
  ends at another instance fails.
- A login removes the token, so a form still open in another tab is too old. Its answer is a redirect
  to the start page and not an error page. The start page opens the cockpit if the user is logged in,
  and else a new form. After a wrong password the form comes back with a token that works.
- The logout stays a plain link, so it has no token. Another site can only sign the user out with it.
- A login page of your own has to be rendered by the backend. It needs a hidden field with the name and
  the value of the request attribute `_csrf`.

The rest of the chain needs no token. Every other request which changes something needs the cookie of
the cockpit, and what keeps another site from using that cookie is in [The login](#the-login).
Never set the matcher wider: the user interface sends no token, so its requests would be refused.

### The token travels in a cookie

The cockpit reads the token from its cookie only. `PassiveJwtSecurityFilter` knows no
`Authorization` header. So the generated backend always uses the cookie, and `Q-TOKEN` is `cookie`.
If the user asks for the header, tell them that the cockpit cannot read it today. Do not generate
a filter of your own for it. Without the header, `Q-HOSTING` `in-front` loses its main reason, a
user interface that loads before the login. It stays an option: an nginx in front of the user
interface and the backend still gives the browser one origin for both, see
[hosting.md](hosting.md).

The same configuration class writes the bean `userDetailsProvider`, a `JwtUserDetailsProvider`.
The library needs it and brings none. Without it the application does not start. It needs no
directory of its own: the library's `jwtMapper` asks the `UserDirectoryService` for the user of
every request, and the details take the groups, the name and the e-mail address from that answer.
Do not write a `jwtMapper` of your own. If you have to, pass the `UserDirectoryService` to
`new JwtAuthenticationTokenMapper(properties, userDirectoryService, groupHierarchyService::resolveGroups)`.

## When a browser goes away

A browser goes away all the time: the user closes a tab, reloads the page, or the laptop sleeps.
Each time the update stream ends from the browser's side. That is normal and no error, so it must
not fill the log with errors and warnings. Two things in the application see to that.

The update stream runs asynchronously. The request that opened it has ended long ago on its thread,
and the stream answers from another one. When the browser closes the tab, Tomcat dispatches the same
request a second time, as an `ASYNC` or an `ERROR` dispatch. Spring Security checks every dispatch.
But `PassiveJwtSecurityFilter` reads the cookie only once per request and does not run again on
this dispatch. So Spring Security finds no login and writes an
`AuthenticationCredentialsNotFoundException` into the log. Sometimes Tomcat finds the connection gone
before Spring does. Then it shows the error page of the stream. The answer has started already, so
Tomcat includes the page, and that dispatch is an `INCLUDE`. The first dispatch was checked already,
so the chain lets these later dispatches through without a check:

```java
.authorizeHttpRequests(requests -> requests
    .dispatcherTypeMatchers(DispatcherType.ASYNC, DispatcherType.ERROR, DispatcherType.INCLUDE)
    .permitAll()
    // then the open matchers and anyRequest(), as above
```

This is the first rule of `guiHttpSecurity`, whatever the login is (`BE-033`). It lets nothing
through that was not checked before: only the server itself can dispatch a request again, so a
request that reaches such a dispatch has passed the chain on its first one.

The second thing is the write to a connection that is gone. The next event or ping of the stream
fails with `java.io.IOException: Broken pipe`, and the log shows "Servlet container error
notification for disconnected client". Spring turns such an error into an
`AsyncRequestNotUsableException`. It is handled and logged at `DEBUG` (`BE-034`). Then a
developer who looks for it still finds it, and nobody else sees it. Since `1.0.0` the library does
this in its `RestfulExceptionHandler`, which answers for every controller of the application, so
the application needs nothing for it. Only with an older library the application handles it in an
advice of its own:

```java
/** A browser that went away, for example a closed tab with an open update stream, is no error. */
@RestControllerAdvice
class ClientWentAway {

  private static final Logger log = LoggerFactory.getLogger(ClientWentAway.class);

  @ExceptionHandler(AsyncRequestNotUsableException.class)
  void ignore(final AsyncRequestNotUsableException clientIsGone) {
    log.debug("The client went away: {}", clientIsGone.getMessage());
  }

}
```

The handler returns nothing, because there is nobody left to answer. Do not lower the level of a
logger of Spring or Tomcat instead: that would hide every other error of the same logger as well.

## The BPMS API

The workflow modules report to the BPMS API below `/bpms/api/v1/**` and `/bpms/api/v1_1/**`. The
application writes its chain as a bean named `bpmsApiHttpSecurity`, with `@Order(1)`. The class
`container/src/main/java/io/vanillabp/cockpit/security/BpmsApiSecurityConfiguration.java` is the
template: HTTP basic with one user from `bpms-api.username` and `bpms-api.password`, the realm
`bpms-api.realm-name`, the role `BpmsApiAuthority.BPMS_API_ROLE`, and a
`NullSecurityContextRepository`, because a workflow module authenticates on every request. Copy it
as it is. The password comes from an environment variable (`Q-BPMS-API-USER`), never from a file in
the repository.

When neither chain is there, the library names the missing one in the log on every start. The
checklist asks that the log names none (`BE-006`).

The plan builds this chain and the actuator chain before the login. Once the application has any
chain, Spring Boot's default chain is gone, and a request which no chain takes is not checked at
all: the GUI API would be open. So the story of this chain also writes a closed `guiHttpSecurity`
with `@Order(99)`, which refuses every request with 401. The login replaces it, see
[The login](#the-login). The application does not start either before it has the bean
`userDetailsProvider`, one `UserDirectoryService` (for `keycloak` and `ldap` the configuration of
the library's directory, see [The user directory](#the-user-directory)) and the two mappers of
`users/` (`BE-011`). So the first story that starts the application writes these as well.

## The user directory

Only the application knows where its users live. The library asks three beans for it:

- `io.vanillabp.cockpit.support.security.usercontext.UserDirectoryService`, from the artifact
  `business-cockpit-spring-boot-support`, which the library brings: finds users for a search, lists
  all users and gets one by id. The user interface needs it to propose a task to a
  person and to show a person. The cockpit also calls `getUser(id)` on every request of a
  logged-in user, because the token carries no groups. The groups are `getAuthorities()` of the
  answer: the groups the user is assigned to, without the group hierarchy, which the cockpit
  resolves itself.
- `io.vanillabp.cockpit.users.model.PersonAndGroupApiMapper`: turns a user or a group into the
  `Person` and `Group` of the GUI API.
- `io.vanillabp.cockpit.users.model.PersonAndGroupMapper`: turns them into the person and group
  the cockpit stores.

`DerivedCockpitApplication` in the tests of `container` shows all three on a fixed list of users.
Where the list comes from is `Q-USER-DIRECTORY`:

- `keycloak`, the default: the users and groups of the Keycloak realm. The library brings this
  directory, so the skill writes no `UserDirectoryService` for it, only the configuration, see
  below. The login and the directory then come from one place, so the ids always match.
- `configuration`: a list of users with their groups in `application.yaml`, below a prefix of the
  application, read with `@ConfigurationProperties`. With `Q-LOGIN-KIND` `form` it also holds each
  password as a `bcrypt` hash. It is the choice when there is no Keycloak, and the default with
  `Q-LOGIN-KIND` `form`. The skill writes this directory in `users/`.
- `ldap`: the users and groups of an LDAP directory. The library brings this directory as well. The
  skill writes the configuration and adds `org.springframework.ldap:spring-ldap-core` to the
  `pom.xml`, without a version. The library does not bring Spring LDAP along.

With `keycloak` or `ldap` the two mappers in `users/` take the library's directory as their
`UserDirectoryService`. Do not write a `UserDirectoryService` next to it: the application does not
start with two.

The users of the directory and the users of the login must be the same people with the same ids.
With OIDC the id is the claim of `Q-OIDC-PROVIDER`, by default `preferred_username`.

`getUser` runs on every request. The directories of the library for Keycloak and LDAP keep each
user with its groups for 14 hours, `business-cockpit.user-directory.cache-duration`. Every night at
2 a.m. in the time zone of the server they empty the whole cache,
`business-cockpit.user-directory.cache-clear-cron`, `-` switches this off. So a group given or
taken away counts the next day at the latest. A removed or disabled user loses the login the same
way: once the directory does not find a user it found before, the login token is not renewed any
more and ends when it expires, twelve hours later at most. With the defaults the login ends at most
26 hours after the change. Operations can empty the cache at once with the actuator endpoint
`userdirectorycache`: a `DELETE` on `/actuator/userdirectorycache`, with the user of operations.
The chain and the exposure of the actuator are in [Operations](#operations). The directory with
`configuration` reads memory and
needs no cache. What the cockpit does with the answer:

- A request of a user the directory does not know goes on, but without groups. The log warns once
  a minute at most for each such user. If the directory knew the user before, the login is not
  renewed any more. `business-cockpit.jwt.cookie.unknown-user-renewal` changes that:
  `refuse-if-known-before` is the default, `refuse` stops the renewal for every unknown user, and
  `allow` renews every login up to `max-login-duration`. Keep the default while the directory and
  the login do not agree on the ids yet, because `refuse` then ends every login after twelve hours.
- If `getUser` throws, the request fails and the log shows the error. The directories of the
  library do that when Keycloak or LDAP does not answer, and the message says what to check.

The library's directories give the groups only from `getUser`. A search and the list of all users
give users without groups, because the cockpit reads only their ids.

### The configuration of the library's directories

With `keycloak`, `application.yaml` names the realm and the client of the directory, the secret
from an environment variable:

```yaml
business-cockpit:
  user-directory:
    type: keycloak
    keycloak:
      server-url: ${KEYCLOAK_URL}
      realm: business-cockpit
      client-id: business-cockpit-directory
      client-secret: ${KEYCLOAK_DIRECTORY_SECRET}
      user-id: username
```

`user-id` is `username` when the login names the user by `preferred_username`, the default of
`Q-OIDC-PROVIDER`. It is `id` when the login names the user by `sub`.

With `ldap`:

```yaml
business-cockpit:
  user-directory:
    type: ldap
    ldap:
      url: ${LDAP_URL}
      base: dc=example,dc=com
      bind-dn: cn=cockpit,ou=services,dc=example,dc=com
      bind-password: ${LDAP_BIND_PASSWORD}
      user-search-base: ou=people
      group-search-base: ou=groups
```

The other keys have defaults for OpenLDAP: users of the object class `inetOrgPerson` with the id in
`uid`, and groups which name their members by DN in `member`. Ask the user for the object class and
the attributes when the directory is an Active Directory. The wiki page
[Security](https://github.com/vanillabp/business-cockpit/wiki/Security) lists every key. The
application tells the rest while it starts: a missing key ends the start, with a line to copy.

## The pictures of persons

Write this part only when the interview says there are pictures of persons (`Q-AVATARS`). Without
it the user interface shows the initials of a person, and the backend has nothing to do.

The GUI API of the cockpit has no picture of a person, and the library brings no endpoint for one.
So the application writes a controller of its own, in `users/`, that serves the picture of a person
by user id:

```
GET /person-pictures/{userId}
```

The source is the directory of the organisation, as `Q-AVATAR-SOURCE` says. For example, with
Microsoft Entra ID the controller asks Microsoft Graph for the photo of the user, with a client of
its own that may read the photos of all users. The secret of that client comes from an environment
variable. With an LDAP directory the picture is often an attribute of the user, for example
`jpegPhoto` or `thumbnailPhoto`. How a user id of the cockpit becomes the key of the source is part
of the answer, for example the user principal name in Entra ID.

The controller answers:

- 200 with the picture, its own content type, for example `image/jpeg`, and
  `X-Content-Type-Options: nosniff`. A content type that is not an image is not passed on; the
  answer is 404 instead.
- 404 when the person has no picture, and also when the source does not know the user. The answer
  does not tell the two apart.
- 404 as well when the source does not answer, with a warning in the log. The user interface keeps
  the initials either way.

Security:

- Only a user who is logged in gets a picture. The path is not one of the open matchers of
  [The login](#the-login), and no other matcher opens it. `anyRequest()` is `authenticated()`, so the
  chain `guiHttpSecurity` protects it like the GUI API.
- Without a login the path answers 401, not a redirect to the provider. Add its pattern
  `/person-pictures/**` to the `defaultAuthenticationEntryPointFor` of the chain, next to
  `/gui/api/**`. A redirect would only make the browser load the login page as a picture.
- Every user who is logged in may see the picture of every person, as they may see the name.
- The user id is checked before it reaches the source: it must not be empty, and it is passed to
  the source as one encoded value, never pasted into a path, a filter or a query of the source
  unescaped.

Caching, as `Q-AVATAR-CACHE` says:

- The controller keeps each picture in the memory of the application for that time, and also the
  fact that a person has none. So it asks the source once per person in that time, not on every
  request. The cache holds a limited number of pictures and drops the oldest first.
- Every answer, 200 and 404, carries `Cache-Control: private, max-age=<seconds>` with the same time.
  `private`, because only a user who is logged in may see it, so no shared cache must keep it. The
  browser then asks again only when the time has run out.

The application names the address for the user interface in `business-cockpit.additional-properties`,
under the key `person-picture-uri`, see [The configuration](#the-configuration). The user interface
asks for no picture without that key. With `Q-HOSTING` `in-front` the nginx image forwards
`/person-pictures/**` to the backend, like the GUI API.

With a backend of the organisation's own, the skill writes none of this. Tell the user that their
backend has to serve the pictures with the same answers, protection and headers, and name the
address in `person-picture-uri`. The path may then be a different one.

## The route to the user interface

The backend passes every path it does not know to the user interface with one proxy route of
Spring Cloud Gateway. With `Q-HOSTING` `behind` the route goes to the nginx image and is always there, see
[project.md](project.md#behind-the-backend-behind). With `embedded` and `behind` it also goes to the
dev server of the user interface, in the profile `ui-dev-server`, so a developer works against the
real backend, see [project.md](project.md#developing-against-the-backend). It is the same route,
only the address differs, so the application writes it once, in `userinterface/`:

```java
@Configuration
@ConditionalOnProperty("user-interface.uri")
public class UserInterfaceRouteConfiguration {

    // after the controllers (order 0), before the static files of the UI jar
    // (Ordered.LOWEST_PRECEDENCE - 1)
    private static final int AFTER_THE_CONTROLLERS = Ordered.LOWEST_PRECEDENCE - 10;

    @Bean
    public RouterFunctionMapping userInterfaceRoute(
            @Value("${user-interface.uri}") final String uri) {
        final var route = GatewayRouterFunctions
            .route("user-interface")
            .route(RequestPredicates.method(HttpMethod.GET).and(RequestPredicates.path("/**")),
                HandlerFunctions.http())
            .before(BeforeFilterFunctions.uri(uri))
            .build();
        final var mapping = new RouterFunctionMapping(route);
        mapping.setOrder(AFTER_THE_CONTROLLERS);
        return mapping;
    }

}
```

Do not make the route a bean of the type `RouterFunction`, as the routes under `/wm/` are. Spring MVC
puts every such bean into its one `RouterFunctionMapping`, and that mapping has the order `-1`: it
is asked before the controllers. A route `/**` there would take every `GET` of the GUI API, whatever
`@Order` it has. Its own mapping with a late order comes after the controllers and after the routes
under `/wm/`. So the GUI API, the login and the proxy of the workflow modules answer as before. The
static files of the UI jar and the shell for an unknown path (`business-cockpit.spa-default-file`) come
after this mapping, so with the route the dev server or the nginx answers them. The route sits behind the security chain like every other path: the paths
below `/assets/` stay open, everything else needs the login, see [The login](#the-login).

`application-ui-dev-server.yaml` holds one value, the address of the dev server on its fixed port:

```yaml
user-interface:
  uri: http://127.0.0.1:5173
```

Two things keep the route from reaching a real Vite dev server, and the small HTTP server of the
tests below shows neither of them:

- The address is `127.0.0.1`, not `localhost`. Vite listens on `localhost`, and Node.js may resolve
  that to the IPv6 address `::1` only, while Java tries `127.0.0.1` first. So the dev server sets
  `server.host: '127.0.0.1'`, see [project.md](project.md#developing-against-the-backend), and the
  backend names the same address.
- The client of the route speaks HTTP/1.1. The JDK `HttpClient` asks a server for HTTP/2 over a
  plain connection (`Upgrade: h2c`), and Vite does not answer that the way the client expects. The
  library brings the client of the gateway, and that client speaks HTTP/1.1 and passes a compressed
  answer on as it is, with its `Content-Encoding`. It holds for this route and for the proxy of
  the workflow modules below `/wm/` (`EXT-059`). So the application writes no client, no
  `ClientHttpRequestFactory` and no `spring.http.clients.imperative.factory` for the gateway. See
  [rough-edges.md](rough-edges.md#the-jdk-client-and-the-vite-dev-server).

With `behind`, `application.yaml` sets `user-interface.uri` to the address of the nginx from the
environment, and the profile `ui-dev-server` replaces it with the dev server. With `embedded`
only the profile sets it, so a deployment never has the route. With `in-front` there is no route
and no such profile.

The integration tests of the backend prove the route with a small HTTP server in place of the dev
server: with the profile, an unknown path and a path below `/assets/` reach that server, and the
GUI API does not; without the profile, the UI jar answers.

## The dashboard

Write this part only when the interview asks for a dashboard with charts by type (`Q-DASHBOARD`).
The GUI API cannot list the distinct values of a field. The types are not configured either,
because then every new workflow module would need a change of the configuration. So the
application writes a controller of its own, in `dashboard/`, which reads the types from the data
the user may see:

```
GET /gui/api/v1/dashboard/user-task-types
GET /gui/api/v1/dashboard/workflow-kinds
```

The first answers a list of `{ bpmnProcessId, taskDefinition, title }`, with `title` a text per
language from `taskDefinitionTitle`. The second answers a list of `{ caseKind }`, the values of
the field of `Q-CASE-KIND`: `bpmnProcessId`, the case title `title` (a text per language), or the
code below `details`. A case without a code gives `null`, which the user interface shows as
"other". The paths
lie below `/gui/api/v1`, so they need a login like every other path of the chain.

The controller asks MongoDB with one aggregation per call: the condition of the list, then a
`$group`. It takes the condition from the library, so the user sees the types of exactly the user
tasks and cases the lists show them. It uses the same visibility as the controller of the task
list and of the case list, see [The controllers of the lists](#the-controllers-of-the-lists), and
the mode `All`, so ended user tasks and cases count too. A type which only ended tasks have is on
the dashboard as well, with an open count of 0.

```java
final var visible = userTaskService.buildUserTasksCriteria(
    UserTaskVisibility.everythingTheUserMayWorkOn(currentUser),
    null,
    UserTaskService.RetrieveItemsMode.All,
    List.of());
final var aggregation = Aggregation.newAggregation(
    Aggregation.match(visible),
    Aggregation.group("bpmnProcessId", "taskDefinition")
        .first("taskDefinitionTitle").as("title"));
return mongoTemplate.aggregate(aggregation, UserTask.class, UserTaskType.class).getMappedResults();
```

For the cases it is `workflowlistService.buildWorkflowlistCriteria` with
`WorkflowVisibility.workflowsAddressedTo(currentUser)`, `null` as the timestamp,
`WorkflowlistService.RetrieveItemsMode.All`, and `null` for the conditions and the business ids,
then a `$group` by the field of `Q-CASE-KIND`. `UserTaskService` and `WorkflowlistService` are
beans of the library.

The answer holds no counts. The user interface asks the count endpoint of the GUI API for them,
up to 20 types in one request, see [behaviour.md](behaviour.md#the-screens). So a count follows the
same rules as the counts next to the primary filters.

With a tile "overdue" (`Q-DASHBOARD`), the same controller also counts the open user tasks whose
`dueDate` lies before now, with the same visibility and the mode `OpenTasksWithFollowUp`:
`GET /gui/api/v1/dashboard/overdue-user-tasks/count`. The integration tests of the backend prove
both lists and the count with two users who see different tasks.

## The configuration

`application.yaml` holds what every environment shares. `container`'s
`src/main/resources/config/application.yaml` is the template, because its values are not on the
application's class path and nobody inherits them:

```yaml
mongodb:
  write-concern: majority
  write-concern-journal: true

spring:
  threads:
    virtual:
      enabled: true
  mvc:
    static-path-pattern: "/**"
  web:
    resources:
      static-locations: "classpath:/static/"

bpms-api:
  realm-name: BPMS-API
  username: ${BPMS_API_USERNAME}
  password: ${BPMS_API_PASSWORD}

business-cockpit:
  spa-default-file: classpath:/static/index.html
  title-short: ...
  title-long: ...
  application-uri: ${COCKPIT_URI}
  default-locale: en
  additional-properties:
    languages: en,de
  jwt:
    hmacSHA256-base64: ${COCKPIT_JWT_KEY}
```

- `spring.mongodb.uri` names MongoDB. Spring Boot 4 no longer reads `spring.data.mongodb`.
- `business-cockpit.jwt.hmacSHA256-base64` is the key the cookie's token is signed with, 32 bytes
  in base64. It comes from the environment. Create it with `openssl rand -base64 32`. Without it
  the cockpit generates a key for each start and does not log it, so every restart logs everybody
  out.
- `business-cockpit.additional-properties` carries the languages of `Q-LANGUAGES` as one string,
  see [gui-api.md](gui-api.md#the-endpoints).
  With `Q-AVATARS` it also carries `person-picture-uri: /person-pictures/{userId}`, see
  [The pictures of persons](#the-pictures-of-persons).
  Put no YAML list below `additional-properties`. The library binds it into a
  `Map<String, Object>`, and Spring Boot turns a list there into an object with the keys `"0"`,
  `"1"` and so on, in no fixed order, so `GET /app/info` hands the user interface an object where it
  expects an array. Write a list as a map instead, keyed by the id, or as one string separated by
  commas, as `languages` is. The user interface puts the entries in the order it needs. The keys
  stay as they are written, `person-picture-uri` is not turned into `personPictureUri`.
- `business-cockpit.default-locale` is `Q-LANGUAGE-DEFAULT`, the language of a notification e-mail
  for a user who picked none. With cockpit 1.0 nobody can pick one, so it is the language of every mail.
- `business-cockpit.spa-default-file` and the static locations only matter for `Q-HOSTING` `embedded`.
  With `behind` the application has the gateway route to the nginx instead, see
  [project.md](project.md#behind-the-backend-behind). Write
  `business-cockpit.spa-default-file: none` then: the nginx answers an unknown path with `index.html`, and
  without the value the library warns at every start that it is missing. A cockpit 1.0 knows
  the key only as `application.spa-default-file`, with the same values. So write that name for 1.0;
  from 1.1 on it still works, and the start names the new one.
- `management.*` exposes the health and the endpoint of the user directory, see
  [Operations](#operations).
- `spring.cloud.gateway.server.webmvc.trusted-proxies` is not set. Without it, a workflow module
  below `/wm/<id>/` gets no `X-Forwarded-*` header, also no `X-Forwarded-Prefix`. A deployment
  that needs them sets it to the addresses of the ingress only, never to `.*`: then any client
  could send `X-Forwarded-Prefix: /wm/other-module`. A module knows its own id and never derives it
  from that header. See [Operations](#operations) and the wiki page
  [Connecting a workflow module](https://github.com/vanillabp/business-cockpit/wiki/Connecting-a-workflow-module).
- With `Q-KAFKA`, `spring.kafka.bootstrap-servers`, `bpms-api.kafka.group-id-suffix` and
  `bpms-api.kafka.topics.workflow`, `.user-task` and `.workflow-module` switch on the reading of
  Kafka. The library also needs the system property `workerId`, so the `README.md` says how to set
  it. `container/src/main/resources/config/application-kafka.yaml` is the template.
- With `Q-MAIL`, `spring.mail.host`, `spring.mail.port`,
  `business-cockpit.notification.smtp.enabled`, `.smtp.from` and
  `business-cockpit.notification.interval` switch on the e-mails.
  `container/src/main/resources/config/application-mailpit.yaml` is the template. The interval is
  one minute by default. A test that waits for a mail sets it to `PT1S` in its own properties, so it
  does not wait a minute. Every key of the library that holds a time takes an ISO-8601 duration
  only. A value like `1s` ends the start.
- The mail of the library links the task and the task list with a path per language. Without a
  configuration it is `/aufgabe/<id>` and `/aufgaben` in German, and `/task/<id>` and `/tasks` in
  every other language. With `Q-ROUTES` the application names its own paths,
  `business-cockpit.notification.task-path.<language>` for the page of a task and
  `business-cockpit.notification.task-list-path.<language>` for the list. The key `default` holds
  the path of every language without a key of its own, and a key adds to the library's defaults:

  ```yaml
  business-cockpit:
    notification:
      task-path:
        default: tasks
        de: aufgaben
      task-list-path:
        default: tasks
        de: aufgaben
  ```

  The user interface still answers the library's paths as well, see
  [behaviour.md](behaviour.md#notifications), because a mail sent before the change carries them.
  Templates of its own are needed only for another wording of the mail.

The application tells the rest while it starts. A value it cannot run without ends the start, and
the message lists every missing key with an example. A feature that is not configured yet gives a
warning. So start it once and follow what it prints.

`application-local.yaml` holds the values for `docker-compose.yaml`: the address of MongoDB, of
Kafka, of Mailpit and of Keycloak, the client secret of the local realm, a JWT key for local use
only, the BPMS API user and the user of operations. The `README.md` starts the application with
the profile `local`.
With `embedded` and `behind`, the profile `ui-dev-server` comes on top of it for a developer of the
user interface, see [The route to the user interface](#the-route-to-the-user-interface).

## Operations

A running cockpit has to tell the platform whether it is alive and ready, give its metrics to the
monitoring, let operations empty the cache of the user directory, and build the right addresses
behind an ingress. This section collects what the generated backend does for that (`BE-037`,
`BE-038`). Whatever is decided per deployment goes into the `README.md`, see
[The README](#the-readme).

### The actuator and its own security chain

The application adds `spring-boot-starter-actuator`, without a version. The library does
not bring Actuator along; its endpoint `userdirectorycache` exists only in an application which has
it. `application.yaml` exposes only what operations needs:

```yaml
management:
  endpoints:
    web:
      exposure:
        # userdirectorycache only when Q-USER-DIRECTORY is keycloak or ldap
        include: health,userdirectorycache
  endpoint:
    health:
      probes:
        enabled: true
      group:
        readiness:
          include: readinessState,mongo
  # only when Q-MAIL is yes
  health:
    mail:
      enabled: false
```

With `Q-MAIL`, `spring-boot-starter-mail` brings a health indicator for the mail server, and
`/actuator/health` goes `DOWN` while the mail server is away. A mail server that is down only delays
the notifications, so `management.health.mail.enabled` is `false`.

The GUI chain refuses `/actuator/**` to every user, see [The login](#the-login). So the actuator
gets a chain of its own, a bean named `actuatorHttpSecurity` with `@Order(98)`, an order below the
99 of the GUI chain:

- `securityMatcher("/actuator/**")`, so it takes nothing else,
- `/actuator/health` and `/actuator/health/**` are open, because the platform asks them without a
  login. They show no details: `management.endpoint.health.show-details` stays at its default,
  `never`,
- every other endpoint needs HTTP basic with one user of operations, built like the user of the
  BPMS API chain, see [The BPMS API](#the-bpms-api). Its name and password come from
  `actuator.username` and `actuator.password`, the realm from `actuator.realm-name`.
  `application.yaml` reads the name and the password from the environment variables
  `ACTUATOR_USERNAME` and `ACTUATOR_PASSWORD`. `application-local.yaml` has values for local use,
- every other path below `/actuator/` is refused, also to the user of operations. Such a path is
  no endpoint, for example one that is not exposed. Without this rule it reaches the route to the
  user interface after the login, which answers it with `index.html` or an error,
- a `NullSecurityContextRepository`, CSRF off, and no redirect to a login page.

```yaml
actuator:
  realm-name: Actuator
  username: ${ACTUATOR_USERNAME}
  password: ${ACTUATOR_PASSWORD}
```

```java
@Bean
@Order(98)
public SecurityFilterChain actuatorHttpSecurity(
        final HttpSecurity http,
        @Value("${actuator.realm-name}") final String realmName,
        @Value("${actuator.username}") final String username,
        @Value("${actuator.password}") final String password) throws Exception {

    final var operations = User.withUsername(username)
        .password("{noop}" + password)
        .roles(OPERATIONS_ROLE)
        .build();

    return http
        .securityMatcher("/actuator/**")
        .userDetailsService(new InMemoryUserDetailsManager(operations))
        .authorizeHttpRequests(requests -> requests
            .requestMatchers(pathPattern("/actuator/health"), pathPattern("/actuator/health/**"))
            .permitAll()
            // EndpointRequest of org.springframework.boot.security.autoconfigure.actuate.web.servlet
            .requestMatchers(EndpointRequest.toAnyEndpoint())
            .hasRole(OPERATIONS_ROLE)
            // a path below /actuator/ which is no exposed endpoint would reach the route to the UI
            .anyRequest()
            .denyAll())
        .httpBasic(basic -> basic.realmName(realmName))
        .securityContext(context -> context.securityContextRepository(new NullSecurityContextRepository()))
        .csrf(AbstractHttpConfigurer::disable)
        .build();
}
```

The order 98 matters only against the GUI chain. Any order below 99 works, and the BPMS API chain
keeps its 1, because the paths of the two do not overlap.

A management port of its own (`management.server.port`) keeps the actuator away from the ingress.
It does not replace the chain: the chain applies on that port as well.

### Liveness and readiness

With `probes.enabled`, the actuator answers `/actuator/health/liveness` and
`/actuator/health/readiness`, also outside Kubernetes. On Kubernetes Spring Boot switches them on
by itself.

- Liveness asks only the state of the application. It never includes MongoDB. A database that is
  down for a minute would otherwise restart every instance of the cockpit, and a restart does not
  bring MongoDB back.
- Readiness includes MongoDB (`mongo`). Without MongoDB the cockpit can answer no list, so the load
  balancer should send no user there until it is back.

`/actuator/health` itself is the sum of every health indicator of the application, not only of
these two groups. The platform asks the two probes, not `/actuator/health`.

### Metrics

Actuator brings Micrometer, but the generated backend exposes no metrics by default. Which
monitoring an organisation uses differs, so offer it as a next step at the hand-over, see
[Handing the cockpit over](../SKILL.md#handing-the-cockpit-over). For Prometheus, add
`micrometer-registry-prometheus` and `prometheus` to the exposure. The scraper then logs in like
any other caller of the actuator chain, or reads the management port.

### Behind an ingress: the addresses of the cockpit

In production an ingress or a load balancer sits in front of the cockpit and often ends TLS there.
The cockpit then has to build its addresses from the `X-Forwarded-*` headers of the ingress: the
redirect URI of the login and the start page after the logout. Spring Boot does that with
`server.forward-headers-strategy`, `native` or `framework`. On Kubernetes it chooses `native` by
itself. With `native`, Tomcat accepts these headers only from the addresses
of `server.tomcat.remoteip.internal-proxies`, by default the private networks. On Kubernetes that
is usually every pod of the cluster, so any pod can claim a wrong host, scheme, port and client
address.

Releases of the cockpit after 1.0.0 warn about that on every start, as long as Tomcat reads these
headers and trusts all private networks. The warning names three ways out. The best one is to set
`server.tomcat.remoteip.internal-proxies` to the addresses of the ingress only, for example
`10\.0\.0\.5|10\.0\.0\.6`. The second is `server.forward-headers-strategy: none`, if nobody needs
the headers. The third is `business-cockpit.trust-forwarded-headers-of-private-networks: true`. It
changes nothing but the warning, so use it only if something else, such as a NetworkPolicy, lets
nobody but the ingress reach the cockpit. The wiki page
[Connecting a workflow module](https://github.com/vanillabp/business-cockpit/wiki/Connecting-a-workflow-module#on-kubernetes-serverforward-headers-strategy-native)
says what each way costs.

The generated `application.yaml` does not set the strategy, because it depends on the deployment.
The `README.md` names it as a setting of a deployment behind an ingress, together with
`server.tomcat.remoteip.internal-proxies`.

### Behind an ingress: the workflow modules below `/wm/<id>/`

`server.forward-headers-strategy` is about the addresses of the cockpit itself. A workflow module
behind the proxy of the cockpit, below `/wm/<id>/`, gets `X-Forwarded-*` headers only when
`spring.cloud.gateway.server.webmvc.trusted-proxies` is set. Without it the gateway removes them
all, also `X-Forwarded-Prefix: /wm/<id>`. The reactive gateway of the cockpit 0.4.x always sent
them, so a module which needs them breaks silently after the upgrade.

`trusted-proxies` is a Java regular expression for the addresses of the proxies the cockpit trusts.
Set it to the addresses of the ingress only, for example `10\.0\.0\.5|10\.0\.0\.6`. Any value
turns the headers on, also a pattern that matches no address: the module then gets only what the
cockpit computes. The pattern decides whether the headers a client sent are kept. The gateway puts
the value of a trusted ingress first and its own after it. So the ingress must overwrite the
`X-Forwarded-*` headers a browser sends, not add to them.

Never set it to `.*`. Then the cockpit trusts the headers of every client. A client that reaches
the cockpit directly can send `X-Forwarded-Prefix: /wm/other-module`, and the module gets
`/wm/other-module,/wm/<id>`, the value of the client first. A module that derives its id, and from
it its rights, from this header could act as another module. A module knows its own id from its
own configuration and never derives it from a header.

The generated `application.yaml` does not set `trusted-proxies` either, because the addresses of
the ingress differ per deployment. The `README.md` names the key, the rule and the warning. The
wiki page
[Connecting a workflow module](https://github.com/vanillabp/business-cockpit/wiki/Connecting-a-workflow-module)
describes what a module receives in each case. Link it instead of copying it.

## The docker-compose.yaml

One `docker compose up` starts everything the application needs on a developer's machine.
`development/docker-compose.yaml` of the `business-cockpit` repository is the template for the
first three:

|  Service  |                      Image                      |                                                         Why                                                         |                    When                     |
|-----------|-------------------------------------------------|---------------------------------------------------------------------------------------------------------------------|---------------------------------------------|
| MongoDB   | `mongo`, the version of the template            | the storage; a replica set, because change streams and the changesets need one                                      | always                                      |
| Kafka     | `apache/kafka`, in KRaft mode                   | the reports of the workflow modules, when they come through Kafka                                                   | only with `Q-KAFKA`                         |
| Mailpit   | `axllent/mailpit`                               | catches the notification e-mails, web interface on port 8025                                                        | always; the application sends with `Q-MAIL` |
| Keycloak  | `quay.io/keycloak/keycloak`, the newest release | the OIDC provider, with the realm of `keycloak/` imported at the start                                              | `Q-LOGIN-KIND` is `oidc`                    |

Pin every image to a version. Where the template names no version, take the newest release tag
of the image on the day you write the file, for example the newest `quay.io/keycloak/keycloak`,
never `latest` or a nightly tag. The tool that updates the dependencies raises it later. MongoDB runs as a single-node replica set. Start it with
`--replSet` and initiate the set in a health check or a setup container, so nobody has to type
`rs.initiate()`. The same setup creates the database `business-cockpit` and a user
`business-cockpit` with the password `business-cockpit` and the role `dbOwner` on that database,
as `development/mongo/` of the template does. `application-local.yaml` connects as that user. The application connects with `directConnection=true`, because the member's name
inside the compose network does not resolve outside it.

Keycloak starts with `start-dev --import-realm`. The compose file mounts `keycloak/realm.json`
into `/opt/keycloak/data/import/`, so Keycloak creates the realm at its first start. The skill
writes that file for local development:

- a realm, by default `business-cockpit`,
- a confidential client, by default `business-cockpit`, with the redirect address
  `http://localhost:8080/login/oauth2/code/<id>`, the start page `http://localhost:8080/` as its
  post-logout redirect URI (the attribute `post.logout.redirect.uris`), and the secret that
  `application-local.yaml` names. Both lists also hold `http://localhost:*`. The integration tests
  start the application on a free port, and without that entry Keycloak refuses their login and
  their logout as an invalid redirect,
- with `Q-USER-DIRECTORY` `keycloak`: a second confidential client, by default
  `business-cockpit-directory`, with service accounts on, only the role `view-users` of
  `realm-management`, the client scope `kc-admin-api` among its `defaultClientScopes`, and its
  secret named in `application-local.yaml`. Without that client scope a newer Keycloak refuses the
  token of the client at its admin REST API. Set `fullScopeAllowed` to `false` on both clients, and
  give the directory client its role through `clientScopeMappings` of `realm-management`. Keycloak
  26.8 warns at every token of a client with full scope that the switch is deprecated,
- the test users, each with a password and the groups they are a member of: the same users as the
  simulator of the UI repository, see
  [project.md](project.md#the-simulator-of-the-ui-repository). These are one user per group of
  `Q-VISIBLE-GROUPS` and `Q-SUB-LISTS`, one user in no group, and the users of each blueprint
  application of the last check, with the ids and groups of its `docker/dev-shell-simulator.yaml`
  (`BE-036`). A user id that several applications name gets the groups of all of them. So the guide to try the cockpit by hand and the blueprints work without editing the
  realm.

There is no mapper for a claim `groups`. The cockpit takes the groups of a user from the user
directory, not from the token, see [The user directory](#the-user-directory).

The groups decide which user tasks and cases a user sees. The `README.md` names the test users with
their groups, tells the developer to add further test users with other groups to `realm.json`, and
to start Keycloak again with an empty volume, so the realm is imported again. These users and the secret are
for a developer's machine only, and the `README.md` says that too.

## Quiet test output

Every test class of the backend uses the output suppression of `io.vanillabp:test-utils`, the
test that starts the application and every integration test below:

```java
import io.vanillabp.integration.test.utils.SuppressOutputExtension;

@ExtendWith(SuppressOutputExtension.class)
@SuppressOutputExtension.SuppressBackgroundOutput
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
class ApplicationStartsTest {
```

Write the two annotations above `@SpringBootTest` and `@Testcontainers`. JUnit registers extensions
in the order they are written, and both register one of their own. What starts before the
suppression prints to the build output.

A green test then prints nothing, and a red test replays what it printed. Without the extension,
the logs of the cockpit, of MongoDB, of Keycloak and of Testcontainers fill the build output. A
stack trace which a passing test logs on purpose, for example for a request without a login, then
looks like an error. Judge a test by the result of Surefire and Failsafe, never by a stack trace in
the log. `@SuppressBackgroundOutput` also drops what the threads of the containers and the
database driver print after the class has finished.

A test which checks the log takes a `CapturedOutput` parameter from the same package. Do not add
Spring Boot's `OutputCaptureExtension` as well: both take over `System.out`. To prove that a
sentence is missing, read `getAllOfThisTest()`, not `getAll()`, which holds the whole class.

## The test that starts the application

One test starts the whole application against MongoDB of Testcontainers, as a replica set, the
way `container/src/test/java/io/vanillabp/derived/cockpit/ApplicationWithoutTheBaseClassTest.java`
does. It sets the few keys the start needs, then asks `GET /gui/api/v1/app/info` and checks the
title. A second request, without a login, to a list answers 401. With OIDC the test needs no
Keycloak: it also checks that a page without a login is sent on to the provider.

The provider is configured with `issuer-uri`, see
[Logging out at the provider](#logging-out-at-the-provider), and Spring reads the discovery
document of the issuer while the application starts. Without a Keycloak the start fails there. An
empty `issuer-uri` does not help, Spring still tries to read it. So such a test points the
registration at a second provider with fixed endpoints, which nobody needs to answer:

```text
--spring.security.oauth2.client.registration.keycloak.provider=keycloak-without-discovery
--spring.security.oauth2.client.registration.keycloak.client-secret=unused
--spring.security.oauth2.client.provider.keycloak-without-discovery.authorization-uri=http://localhost:1/auth
--spring.security.oauth2.client.provider.keycloak-without-discovery.token-uri=http://localhost:1/token
--spring.security.oauth2.client.provider.keycloak-without-discovery.jwk-set-uri=http://localhost:1/certs
--spring.security.oauth2.client.provider.keycloak-without-discovery.user-name-attribute=preferred_username
```

A provider without discovery gives the registration no grant type and no redirect address. So
`application.yaml` names both in the registration, `authorization-grant-type: authorization_code`
and `redirect-uri: "{baseUrl}/login/oauth2/code/{registrationId}"`, or the start fails with
"authorizationGrantType cannot be null". Every other test that starts the application without a
Keycloak needs the same keys. Keep them in one helper class of the tests.

This test proves that the generated application starts and that nothing of the library is missing.
The end-to-end tests of the UI repository do not start this backend. They run against the
TypeScript simulator of the UI repository, see [project.md](project.md#the-simulators). The login
and the lists are proven by the integration tests of this repository, see below.

## The integration tests of the backend

The backend repository has integration tests of its own. They prove what only the backend does,
and they use no mocks and change no data directly. The data comes in the way it comes in
production: the test tells the simulator of the backend to call an API of the cockpit, for example
the BPMS API to report a case or a user task. The simulator is Java code in the tests of the
repository, simulator 2 of [the list of simulators](project.md#the-simulators). The test then
checks the result from the outside, through the GUI API. Most of the time that is enough. Where it
helps, it also reads the state inside, for example records loaded through a repository of the
Spring test context, when the effect outside comes only with a delay.

They prove:

- the login of `Q-LOGIN-KIND`. With `oidc`, a request without a login is sent on to Keycloak. The
  test follows the redirects with an HTTP client that keeps cookies, sends the login form of
  Keycloak and comes back with the cookie of the cockpit. Then `GET /gui/api/v1/app/current-user`
  shows the user with the groups from the user directory (`BE-007`). With `form`, the login form of the
  backend does the same (`BE-009`). The test reads the token from the hidden field `_csrf` of the form
  and sends it along. It drops the cookie `JSESSIONID` before that, as if another instance answered. A
  login without the token sets no cookie of the cockpit, and the GUI API still answers 401 (`BE-046`).
  A `GET` of `/logout` ends the login,
- a login across two instances, with `oidc` (`BE-039`). The test starts the application twice on the same
  MongoDB and with the same signing key. The login starts at one instance, and the test sends the way
  back from Keycloak to the other one. The login succeeds and the browser gets the page it asked for,
  also when the test drops every `JSESSIONID`. `ALoginAtAnOpenIdConnectProviderTest` of `container` does
  the same with a provider played by a test server,
- with cockpit 1.1 or later, the end of the update streams at a logout (`BE-040`): a user opens
  `GET /gui/api/v1/updates`, `/logout` ends the stream, and its last event is `CLOSING` with the reason
  `LOGOUT`,
- the logout. With `Q-LOGOUT` `provider`, `/logout` deletes both cookies and sends the browser to
  the `end_session_endpoint` of Keycloak with `id_token_hint`, and the next request asks for a new
  login (`BE-032`, `AUTH-007`). With `cockpit` or `none`, the login writes no `bc-id-token`, and
  `/logout` answers 200 with the page that says so, without a `Location` header, and deletes the
  cookie of the cockpit, so the GUI API answers 401 again. The page also answers a browser without
  a login. The session at Keycloak still holds: the next visit of the start page comes back from
  Keycloak with a new cookie of the cockpit, and the login form of Keycloak never shows (`AUTH-011`),
- a browser that goes away. The test opens `GET /gui/api/v1/updates` with a login, closes the
  connection and waits for the next ping. The log of this test, `getAllOfThisTest()` of the
  `CapturedOutput` parameter (see [Quiet test output](#quiet-test-output)), then has no
  `AuthenticationCredentialsNotFoundException`, and no error or warning about the closed connection
  (`BE-033`, `BE-034`),
- the actuator (`BE-037`): `/actuator/health/liveness` and `/actuator/health/readiness` answer
  without a login. `/actuator/health` answers `UP` without details, also while the mail server is
  away. Every other endpoint answers 401 without the user of operations, and a user logged in to
  the cockpit gets 401 there as well. A path below `/actuator/` that is not exposed answers 403 to
  the user of operations. While MongoDB does not answer, liveness stays `UP` and readiness answers
  503, and readiness is `UP` again once MongoDB is back.
  [operations-test.md](operations-test.md) has this test as a reference, together with the test of
  `BE-038`,
- every list of `Q-LIST-CONTROLLERS`: it answers, and it shows each test user only the user tasks
  and cases that user may see (`BE-004`). The simulator reports the data through the BPMS API
  first, then the test reads the lists as different users,
- with `Q-AVATARS`, the pictures of persons: a picture for a person who has one, 404 for a person
  who has none, 401 without a login, the `Cache-Control` header, and that the source is asked once
  per person within the time of `Q-AVATAR-CACHE` (`BE-021`, `BE-022`, `BE-023`). The simulator
  stands in for the source of `Q-AVATAR-SOURCE`, for example as an HTTP server that answers like
  Microsoft Graph, and counts the requests.

They start the application the way the test above does, with MongoDB of Testcontainers, and with
`oidc` also a Keycloak of Testcontainers that imports `keycloak/realm.json`. They are plain Java
tests and need no browser, so the repository stays without a `package.json` (`PKG-014`).
`Q-E2E-TOOL` holds for the UI repository only.

Two settings keep them fast and right:

- A test that adds a user or a group to Keycloak or LDAP first empties the cache of the user
  directory, with `DELETE /actuator/userdirectorycache`. Otherwise the directory answers from its
  cache, for up to 14 hours, and the new user has no groups, see
  [The user directory](#the-user-directory). `application.yaml` exposes this endpoint with
  keycloak and LDAP, and the test sends the request with the user of operations, see
  [Operations](#operations).
- A test that waits for a notification mail sets `business-cockpit.notification.interval` to `PT1S`,
  see [The configuration](#the-configuration). The cockpit sends mails only to users who used it
  within the last 90 days (`business-cockpit.notification.recipients-active-within`). It notes that
  use when `GET /gui/api/v1/app/current-user` answers a logged-in user, not at the login itself. So
  the test calls this endpoint after the login, as the user interface does, before it reports the
  user task.

## The README

The `README.md` of the backend repository says:

- how to start it: `docker compose up`, then the application with the profile `local`, and the
  system property `workerId` when Kafka is read,
- which users exist locally and with which password, and that they are for local use only,
- with `Q-LOGIN-KIND` `oidc`: the test users of `keycloak/realm.json` with their groups, that the
  developer adds further test users with other groups there, because the groups decide which
  user tasks and cases a user sees, and how to import the realm again,
- which environment variables a real deployment sets: the MongoDB address, the JWT key, the BPMS
  API user, the user of operations for the actuator, the client secret of the provider, the mail
  server,
- for a deployment behind an ingress, see [Operations](#operations):
  `server.forward-headers-strategy` and `server.tomcat.remoteip.internal-proxies` for the addresses
  of the cockpit, and `spring.cloud.gateway.server.webmvc.trusted-proxies` for
  the workflow modules below `/wm/<id>/`, with the addresses of the ingress only, the warning
  against `.*`, and a link to the wiki page
  [Connecting a workflow module](https://github.com/vanillabp/business-cockpit/wiki/Connecting-a-workflow-module)
  (`BE-038`),
- the order of the builds, see
  [project.md](project.md#why-the-ui-repository-builds-the-types-jar): the cockpit release, then the
  user interface, then this repository,
- with `embedded`, that `npm run publish:snapshot` in the UI repository installs the UI jar of the
  snapshot into the local Maven repository, where this build finds it for a snapshot `ui.version`,
- how a new version of the user interface gets in: a new value of `ui.version`,
- with `embedded` and `behind`, a section "Developing the user interface": start the application
  with the profiles `local,ui-dev-server`, for example
  `mvn spring-boot:run -Dspring-boot.run.profiles=local,ui-dev-server`, run `npm run dev` in the
  UI repository, and open the address of the backend, not the one of the dev server. It names the
  address of the dev server in `application-ui-dev-server.yaml` and says that the backend then
  serves no file of the UI jar.

