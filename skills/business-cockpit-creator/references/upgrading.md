# Upgrading a generated user interface

*Part of the description in [`../SKILL.md`](../SKILL.md).*

A later version of this skill brings a new reference. `reference-1.0.0.md` stays next to the current
`reference-1.1.0.md` for that. An agent
who upgrades a generated user interface does this:

1. Read the reference version at the top of the project's `CHECKLIST.md`.
2. Diff `reference-<old>.md` against `reference-<new>.md`. The ids show what is new, what changed
   and what was removed.
3. Apply only that difference to the project and to its `CHECKLIST.md`. The `CUST-` items stay as
   they are.
4. Ask the interview questions that are new in this version: those whose id has no section in
   `INTERVIEW.md` yet, see
   [interview.md](interview.md#a-newer-version-of-the-skill).

Do this as a plan of stories, not in one go, see
[Update jobs](working-in-stories.md#update-jobs).

## The types jar moves into the UI repository

An older text of reference 1.0.0 built the types jar with Java: as the module `types` of the backend
repository, or as a project of its own. Such a project keeps working. Its `CHECKLIST.md` has
the reference version 1.0.0 already, but it does not have the ids `PKG-072` to `PKG-076` and
`BE-043` to `BE-045`. Take them over with the items they replace, and move the jar like this:

1. In the UI repository, copy the scripts and build the jar, as
   [The types jar](project.md#the-types-jar) says. Keep the coordinates and the Java package of
   `Q-TYPES-JAR`, so a workflow module changes only the version.
2. The jar now has the version of the user interface. That version must be higher than the last one
   of the old types jar. If it is not, raise the version of the user interface first.
3. Publish the user interface, and let one workflow module build against the new types jar.
4. Delete the module `types`, or the project of its own, with `WriteUiUriTypes.java` and the property
   `bc-types.registry`.
5. With a local npm registry: move the service `verdaccio`, its volume and `verdaccio/config.yaml`
   into the UI repository, see [The local registry](project.md#the-local-registry). Stop the old one
   first, because both use port 4873. The new one starts empty, so run `npm run publish:snapshot`
   again.
6. The backend repository now has one module. You may move `application` to the root and drop the
   parent, see [The layout](backend.md#the-layout). Nothing depends on that. If you leave it, mark
   `BE-045` as "not chosen" and say why.

## The login form asks for a CSRF token

An older text of reference 1.0.0 built the chain with a login form without `BE-046`. If `Q-LOGIN-KIND`
is `form`, take `BE-046` over into `CHECKLIST.md`, with the new text of `BE-005`. Then change the chain
as [A login form](backend.md#a-login-form) shows: `csrf(..)`, `accessDeniedHandler(..)` and
`logoutRequestMatcher(..)` belong together. Without the last one, the logout link of the menu shows a
question instead of logging the user out. Every test which sends the login form needs the token.
With `Q-LOGIN-KIND` `oidc` nothing changes.

## A newer Spring Boot, and the newest snapshot

An older text of reference 1.0.0 did not have the ids `BE-047` and `PKG-077`. Take them over into
`CHECKLIST.md`:

- `BE-047` replaces `BE-044`. It also allows a newer Spring Boot than the one the cockpit is built
  with, see [A newer Spring Boot](backend.md#a-newer-spring-boot). A backend which followed `BE-044`
  follows `BE-047` as well, so nothing changes there.
- `PKG-077` is new. Without it, a workflow module gets the first snapshot of a package for ever, see
  [The dist-tag latest before the first release](project.md#the-dist-tag-latest-before-the-first-release).
  Change `scripts/publish-snapshot.mjs`.

## The local registry on this machine only

An older text of reference 1.0.0 opened the port of the local npm registry to the whole network. If
`Q-NPM-SCOPE` names no registry, take `PKG-078` over into `CHECKLIST.md` and write
`"127.0.0.1:4873:4873"` into the `docker-compose.yaml` of the UI repository. Then run
`docker compose up -d` again. The published packages stay, because they lie in the volume. In a dev
container, see [The local registry](project.md#the-local-registry).
