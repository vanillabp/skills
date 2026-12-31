# The test of operations

*Part of the description in [`../SKILL.md`](../SKILL.md).*

This page has two tests for the backend repository, one for `BE-037` and one for `BE-038`. They
were written for a backend the skill generated, with `oidc`, Keycloak as the user directory and
`Q-MAIL`, and they pass there. Take them as a start and change what your interview chose
differently. What the backend must do is in
[backend.md](backend.md#operations). The checklist items are in
[reference-1.0.0.md](reference-1.0.0.md).

1. [The actuator](#the-actuator)
2. [Behind an ingress](#behind-an-ingress)

## The actuator

The test starts the whole application, the way
[The integration tests of the backend](backend.md#the-integration-tests-of-the-backend) start it.
It proves `BE-037`:

- the health and the two probes answer without a login, and the health shows no details,
- every other endpoint asks for HTTP basic with the realm `Actuator`, also from a user who is
  logged in to the cockpit,
- the user of operations empties the cache of the user directory, and gets 403 for an endpoint that
  is not exposed,
- while MongoDB does not answer, liveness stays `UP` and readiness answers 503. When MongoDB is
  back, readiness is `UP` again.

Some parts depend on the interview:

- With `Q-LOGIN-KIND` `form`, the class `Browser` sends the login form of the backend instead of
  the one of Keycloak. It reads the token from the hidden field `_csrf` of the form first and sends it
  along, see [backend.md](backend.md#a-login-form). Without Keycloak as the provider or the user directory, the test needs no
  Keycloak container.
- Without `Q-USER-DIRECTORY` `keycloak` or `ldap` there is no `userdirectorycache`. Take another
  endpoint for the user of operations, for example `/actuator` itself, which lists the endpoints.
- With `Q-MAIL`, the test starts no mail server on purpose. So `theHealthAnswersWithoutALoginAndShowsNoDetails`
  also proves that a missing mail server does not turn the health `DOWN`.

The test pauses the MongoDB container instead of stopping it. A paused container keeps its port,
so MongoDB comes back at the same address. While it is paused, MongoDB does not refuse a
connection, it just does not answer. With the defaults of the driver, the health of MongoDB then
waits up to 30 seconds for a server, and a read on an open connection has no time limit at all. So
the test sets short timeouts in the address of MongoDB.

Use the MongoDB image of `docker-compose.yaml`. If that image does not start on your machine, take a
newer one for the test.

```java
package <base package>.operations;

import static org.assertj.core.api.Assertions.assertThat;

import <base package>.CockpitApplication;
import io.vanillabp.integration.test.utils.SuppressOutputExtension;
import java.io.IOException;
import java.net.CookieManager;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpRequest.BodyPublishers;
import java.net.http.HttpResponse;
import java.net.http.HttpResponse.BodyHandlers;
import java.nio.file.Path;
import java.time.Duration;
import java.time.Instant;
import java.util.Base64;
import java.util.regex.Pattern;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.web.server.LocalServerPort;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.testcontainers.containers.GenericContainer;
import org.testcontainers.containers.wait.strategy.Wait;
import org.testcontainers.mongodb.MongoDBContainer;
import org.testcontainers.utility.MountableFile;

/**
 * Proves BE-037 against the whole application: the platform asks the health and the probes without
 * a login, every other actuator endpoint needs the user of operations, and a user of the cockpit
 * gets none of them. Liveness stays up while MongoDB is gone, and readiness goes down until it is
 * back.
 */
@ExtendWith(SuppressOutputExtension.class)
@SuppressOutputExtension.SuppressBackgroundOutput
@SpringBootTest(classes = CockpitApplication.class, webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
@ActiveProfiles("local")
class TheActuatorTest {

    private static final String OPERATIONS = "operations:local-operations-password";

    private static final MongoDBContainer MONGODB = new MongoDBContainer("mongo:<the version of docker-compose.yaml>").withReplicaSet();

    private static final GenericContainer<?> KEYCLOAK = new GenericContainer<>("quay.io/keycloak/keycloak:26.8.2")
        .withCopyFileToContainer(
            MountableFile.forHostPath(Path.of("..", "keycloak", "realm.json").toAbsolutePath()),
            "/opt/keycloak/data/import/realm.json")
        .withEnv("KC_BOOTSTRAP_ADMIN_USERNAME", "admin")
        .withEnv("KC_BOOTSTRAP_ADMIN_PASSWORD", "admin")
        .withCommand("start-dev", "--import-realm")
        .withExposedPorts(8080)
        .waitingFor(Wait.forHttp("/realms/business-cockpit").forPort(8080).withStartupTimeout(Duration.ofMinutes(3)));

    private static final Pattern ACTION_OF_THE_LOGIN_FORM = Pattern.compile("<form[^>]*action=\"([^\"]*)\"");

    @BeforeAll
    static void startTheServices() {
        MONGODB.start();
        KEYCLOAK.start();
    }

    @DynamicPropertySource
    static void tellTheApplicationWhereTheServicesAre(final DynamicPropertyRegistry properties) {
        // Short timeouts, so the health of MongoDB says DOWN within seconds once MongoDB stops
        // answering, and not after the driver's default of 30 seconds or never.
        properties.add("spring.mongodb.uri", () -> withOptions(MONGODB.getReplicaSetUrl(),
            "serverSelectionTimeoutMS=2000&connectTimeoutMS=2000&socketTimeoutMS=2000"));
        properties.add("spring.security.oauth2.client.provider.keycloak.issuer-uri",
            () -> keycloakUri() + "/realms/business-cockpit");
        properties.add("business-cockpit.user-directory.keycloak.server-url", TheActuatorTest::keycloakUri);
    }

    private static String withOptions(final String uri, final String options) {
        return uri + (uri.contains("?") ? "&" : "?") + options;
    }

    private static String keycloakUri() {
        return "http://" + KEYCLOAK.getHost() + ":" + KEYCLOAK.getMappedPort(8080);
    }

    @LocalServerPort
    private int port;

    private final HttpClient client = HttpClient.newBuilder()
        .followRedirects(HttpClient.Redirect.NEVER)
        .build();

    @Test
    void theHealthAnswersWithoutALoginAndShowsNoDetails() throws Exception {
        final var health = send("GET", "/actuator/health", null);

        assertThat(health.statusCode()).isEqualTo(HttpStatus.OK.value());
        assertThat(health.body()).contains("\"status\":\"UP\"").doesNotContain("components", "details");
    }

    @Test
    void theProbesAnswerWithoutALogin() throws Exception {
        assertThat(send("GET", "/actuator/health/liveness", null).statusCode()).isEqualTo(HttpStatus.OK.value());
        assertThat(send("GET", "/actuator/health/readiness", null).statusCode()).isEqualTo(HttpStatus.OK.value());
    }

    @Test
    void everyOtherEndpointAsksForTheBasicLoginOfOperations() throws Exception {
        for (final var path : new String[] { "/actuator", "/actuator/userdirectorycache", "/actuator/env",
                "/actuator/beans" }) {
            final var answer = send("GET", path, null);
            assertThat(answer.statusCode()).as(path).isEqualTo(HttpStatus.UNAUTHORIZED.value());
            assertThat(answer.headers().firstValue(HttpHeaders.WWW_AUTHENTICATE)).as(path)
                .hasValueSatisfying(value -> assertThat(value).startsWith("Basic realm=\"Actuator\""));
        }
        assertThat(send("DELETE", "/actuator/userdirectorycache", null).statusCode())
            .isEqualTo(HttpStatus.UNAUTHORIZED.value());
        assertThat(send("DELETE", "/actuator/userdirectorycache", "operations:wrong").statusCode())
            .isEqualTo(HttpStatus.UNAUTHORIZED.value());
    }

    @Test
    void theUserOfOperationsEmptiesTheCacheOfTheUserDirectory() throws Exception {
        assertThat(send("DELETE", "/actuator/userdirectorycache", OPERATIONS).statusCode())
            .isEqualTo(HttpStatus.NO_CONTENT.value());
    }

    @Test
    void anEndpointWhichIsNotExposedIsRefusedToTheUserOfOperations() throws Exception {
        assertThat(send("GET", "/actuator/env", OPERATIONS).statusCode()).isEqualTo(HttpStatus.FORBIDDEN.value());
        assertThat(send("GET", "/actuator/beans", OPERATIONS).statusCode()).isEqualTo(HttpStatus.FORBIDDEN.value());
    }

    @Test
    void aUserOfTheCockpitGetsNoActuatorEndpointButTheHealth() throws Exception {
        final var clerk = new Browser("clerk");
        assertThat(clerk.send("GET", "/gui/api/v1/app/current-user").statusCode())
            .as("the login of the clerk works").isEqualTo(HttpStatus.OK.value());

        assertThat(clerk.send("DELETE", "/actuator/userdirectorycache").statusCode())
            .isEqualTo(HttpStatus.UNAUTHORIZED.value());
        assertThat(clerk.send("GET", "/actuator").statusCode()).isEqualTo(HttpStatus.UNAUTHORIZED.value());
        assertThat(clerk.send("GET", "/actuator/health").statusCode()).isEqualTo(HttpStatus.OK.value());
    }

    @Test
    void livenessStaysUpAndReadinessGoesDownWhileMongoDbIsGone() throws Exception {
        final var docker = MONGODB.getDockerClient();
        docker.pauseContainerCmd(MONGODB.getContainerId()).exec();
        try {
            final var liveness = send("GET", "/actuator/health/liveness", null);
            assertThat(liveness.statusCode()).isEqualTo(HttpStatus.OK.value());
            assertThat(liveness.body()).contains("\"status\":\"UP\"");

            final var readiness = send("GET", "/actuator/health/readiness", null);
            assertThat(readiness.statusCode()).isEqualTo(HttpStatus.SERVICE_UNAVAILABLE.value());
            assertThat(readiness.body()).contains("\"status\":\"DOWN\"");
        } finally {
            docker.unpauseContainerCmd(MONGODB.getContainerId()).exec();
        }

        assertThat(readinessIsBackWithin(Duration.ofSeconds(60))).as("readiness after MongoDB is back").isTrue();
    }

    private boolean readinessIsBackWithin(final Duration time) throws Exception {
        final var end = Instant.now().plus(time);
        while (Instant.now().isBefore(end)) {
            if (send("GET", "/actuator/health/readiness", null).statusCode() == HttpStatus.OK.value()) {
                return true;
            }
            Thread.sleep(500);
        }
        return false;
    }

    private HttpResponse<String> send(final String method, final String path, final String credentials)
            throws IOException, InterruptedException {
        final var request = HttpRequest.newBuilder(URI.create("http://localhost:" + port + path))
            .timeout(Duration.ofSeconds(30))
            .method(method, BodyPublishers.noBody());
        if (credentials != null) {
            request.header(HttpHeaders.AUTHORIZATION,
                "Basic " + Base64.getEncoder().encodeToString(credentials.getBytes()));
        }
        return client.send(request.build(), BodyHandlers.ofString());
    }

    /** A browser which has logged in at Keycloak and keeps the cookie of the cockpit. */
    private final class Browser {

        private final HttpClient browser = HttpClient.newBuilder()
            .cookieHandler(new CookieManager())
            .followRedirects(HttpClient.Redirect.NEVER)
            .build();

        Browser(final String user) throws Exception {
            var answer = send(HttpRequest.newBuilder(uri("/")).header("Accept", "text/html"));
            while (answer.statusCode() == HttpStatus.FOUND.value()) {
                answer = send(HttpRequest.newBuilder(uri("/").resolve(answer.headers().firstValue("Location").orElseThrow()))
                    .header("Accept", "text/html"));
            }
            final var form = ACTION_OF_THE_LOGIN_FORM.matcher(answer.body());
            assertThat(form.find()).as("login form of Keycloak").isTrue();
            answer = send(HttpRequest.newBuilder(URI.create(form.group(1).replace("&amp;", "&")))
                .header("Content-Type", "application/x-www-form-urlencoded")
                .POST(BodyPublishers.ofString("username=" + user + "&password=" + user)));
            assertThat(answer.statusCode()).isEqualTo(HttpStatus.FOUND.value());
            send(HttpRequest.newBuilder(URI.create(answer.headers().firstValue("Location").orElseThrow())));
        }

        HttpResponse<String> send(final String method, final String path) throws Exception {
            return send(HttpRequest.newBuilder(uri(path)).method(method, BodyPublishers.noBody()));
        }

        private HttpResponse<String> send(final HttpRequest.Builder request) throws IOException, InterruptedException {
            return browser.send(request.build(), BodyHandlers.ofString());
        }

        private URI uri(final String path) {
            return URI.create("http://localhost:" + port + path);
        }

    }

}
```

## Behind an ingress

`BE-038` is about text, so this test reads files. Both settings depend on the addresses of the
ingress of one deployment. So `application.yaml` sets neither, and the `README.md` tells the
deployment what to set, see [backend.md](backend.md#the-readme). The sentences the test looks for
are the ones of your `README.md`. Change them where your text says the same in other words.

```java
package <base package>.operations;

import static org.assertj.core.api.Assertions.assertThat;

import java.nio.file.Files;
import java.nio.file.Path;
import org.junit.jupiter.api.Test;

/**
 * Proves BE-038. Both settings for a deployment behind an ingress depend on the addresses of that
 * ingress, so the shared configuration sets neither, and the README tells the deployment how.
 */
class TheDeploymentBehindAnIngressTest {

    private static final Path CONFIGURATION = Path.of("src", "main", "resources", "config", "application.yaml");

    private static final Path README = Path.of("..", "README.md");

    @Test
    void theSharedConfigurationTrustsNoForwardedHeaders() throws Exception {
        assertThat(Files.readString(CONFIGURATION)).doesNotContain("forward-headers-strategy", "trusted-proxies");
    }

    @Test
    void theReadmeNamesBothSettingsWithTheWarning() throws Exception {
        // The README wraps its lines, so the test reads it as one line.
        assertThat(Files.readString(README).replaceAll("\\s+", " "))
            .contains("server.forward-headers-strategy")
            .contains("spring.cloud.gateway.server.webmvc.trusted-proxies")
            .contains("Never set it to `.*`")
            .contains("never derives its id from `X-Forwarded-Prefix`")
            .contains("https://github.com/vanillabp/business-cockpit/wiki/Connecting-a-workflow-module");
    }

}
```
