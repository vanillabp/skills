# Feature: open a case by its business id

*A feature prompt of the skill [`business-cockpit-creator`](../SKILL.md). Run it against a cockpit
the skill generated already.*

Other systems know a case by its business id, for example the number of a loan request or of an
order. They do not know the id of the case in the cockpit. With this feature such a system links
into the cockpit with the business id alone:

```text
https://cockpit.example.com/workflows?businessId=LR-2026-0042
```

If exactly one case the user may see has this business id, the page of that case opens. If several
have it, the case list opens, narrowed to them. If none has it, the case list says so.

**Contents:**

1. [Before you start](#before-you-start)
2. [What the user sees](#what-the-user-sees)
3. [How it asks the GUI API](#how-it-asks-the-gui-api)
4. [Checklist items](#checklist-items)
5. [How to build it](#how-to-build-it)
6. [What can go wrong](#what-can-go-wrong)

## Before you start

Do the resume step of the skill first, see
[Start here: resume](../SKILL.md#start-here-resume). This feature is a new wish of the customer.
So it is planned as [A new wish of the customer](../references/working-in-stories.md#a-new-wish-of-the-customer)
says: first the items in `CHECKLIST.md`, then the stories.

Ask one question, the same way as the questions of the interview, and write the answer into
`INTERVIEW.md` as the section `Q-BUSINESS-ID-LINK`:

|          Id          |                                                                                                         Question                                                                                                         |                                                      Default the agent proposes                                                      |
|----------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------------------------------|
| `Q-BUSINESS-ID-LINK` | Which address do other systems use to open a case by its business id? The business id goes into a query parameter, not into the path: a business id may hold a `/` or other characters that a path segment cannot carry. | the path of the case list of every language with the query parameter `businessId`, for example `/workflows?businessId=<business id>` |

Read these sections of the skill before you write code:

- [The case list](../references/behaviour.md#the-case-list) and
  [The page of a case](../references/behaviour.md#the-page-of-a-case),
- [Translated paths](../references/behaviour.md#translated-paths), when `Q-ROUTES` is translated,
- [Filtering over reported business data](../references/gui-api.md#filtering-over-reported-business-data),
  the paragraph about `businessIds`,
- [How it works](../references/behaviour.md#how-it-works) of the live updates, step 3.

## What the user sees

The user opens the address of `Q-BUSINESS-ID-LINK`, from a link in another system or typed by hand.

1. **One case.** Exactly one case the user may see has the business id, running or ended. The page
   of that case opens. The router replaces the address with the address of the case page, so the
   back button does not lead to the lookup again.
2. **Several cases.** More than one case has the business id. This happens when two workflow
   modules use the same business id, or one module started several cases for it. The case list
   opens, narrowed to these cases. Above the rows a chip shows the narrowing, for example
   "Business id: LR-2026-0042". Its close icon removes the narrowing and the query parameter, and
   the whole case list shows again.
3. **No case.** No case the user may see has the business id. The case list opens narrowed as in
   2, and the empty list says "No case with the business id LR-2026-0042". The text does not say
   whether such a case exists and the user may not see it, or whether it does not exist at all: the
   server does not tell these apart, and the user interface must not guess.

While the list is narrowed, everything else of the case list works as usual: the primary filters
with their counts, search, filter per column, sort, paging and live updates. The counts in the
status line count the narrowed list. The counts in the header toggle do not change: they always
count the whole list, see [Counts](../references/behaviour.md#counts).

Use the word for a case from `Q-WORDING` in every text. With `Q-ROUTES` translated, the path of the
case list of every language takes the query parameter, and the query parameter keeps its name in
every language. Replacing the address with the path of the viewer's language keeps it, as every
query parameter (`NAV-028`).

## How it asks the GUI API

The business id is matched with the field `businessIds` of the case list, never with a search.

- **The lookup.** One request decides between the three cases above: `POST /workflow` with
  `businessIds: [<business id>]`, `mode: All`, `pageNumber: 0` and `pageSize: 2`. `All` finds
  running and ended cases, so a link to an ended case still opens it. Two rows are enough to tell
  one from several. If `page.totalElements` is 1, open the page of `workflows[0].id`. Otherwise
  show the narrowed list.
- **The narrowed list.** It is the one list component of the cockpit (`WL-014`), not a second list.
  It sends `businessIds: [<business id>]` with every request of the case list: `POST /workflow`,
  `PUT /workflow` where the live updates use it, and the counts of the status line with
  `POST /workflow/count`. Its primary filter
  stays the one the user chose, as for the whole list. So with the default primary filter an ended
  case does not show until the user switches to the primary filter of ended cases, and the status
  line shows how many there are.
- **Suggestions.** The suggestions for the search field (`OPTIONS /workflow`) take no
  `businessIds`. While the list is narrowed they come from the whole list. That is acceptable. Do
  not filter them in the browser.

`businessIds` is an exact match: the server compares the whole value, with upper and lower case.
Never send the business id as a `SearchQuery` on the path `businessId` instead. A search matches
the text anywhere in the value, so `LR-1` would also find `LR-10` and `LR-117`, and the lookup
would open the wrong case or show cases the link did not mean.

An empty `businessIds` array means "no narrowing" to the server. It answers the whole list. So an
empty or missing query parameter is no lookup: the case list opens as usual. Trim the value, and
treat a value of only spaces as missing.

The server only ever returns cases the user may see. So the feature needs no change in the backend
and no rights check in the user interface (`AUTH-005`).

## Checklist items

Add these items to `CHECKLIST.md`, with the next free `CUST-` numbers, and with `Q-BUSINESS-ID-LINK`
in the column "Applies". Each end-to-end test names its item.

|                                                                                                                                                     Item                                                                                                                                                     |
|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| The address of `Q-BUSINESS-ID-LINK` with a business id that exactly one visible case has, running or ended, opens the page of that case and replaces the address with the address of the case page, without a new entry in the history.                                                                      |
| With a business id that several visible cases have, the case list opens narrowed to them, with a chip that names the business id; the close icon of the chip removes the narrowing and the query parameter.                                                                                                  |
| With a business id that no visible case has, the case list opens narrowed and says that no case has this business id, without saying whether such a case exists.                                                                                                                                             |
| The lookup and every request of the narrowed list (`POST /workflow`, `PUT /workflow` where the list uses it, the counts of its status line) send the business id in `businessIds`, and none of them sends it as a `SearchQuery`; a business id that is the start of another one does not find the other one. |
| A missing, empty or blank query parameter opens the whole case list and sends no `businessIds`.                                                                                                                                                                                                              |
| While the list is narrowed, the counts in the header toggle still count the whole list.                                                                                                                                                                                                                      |

The item `LIVE-025` of the reference applies from now on: the case list sends `businessIds`. If the
project marked it as "not chosen", or if a test checks that no list sends `businessIds`, change both
in the same story: the item applies, and its test proves that a live update of the narrowed list
shows only rows of that business id.

## How to build it

Put the feature into the slice `customer`, as
[A new wish of the customer](../references/working-in-stories.md#a-new-wish-of-the-customer) says.
It fits into one or two stories. A good order:

1. The narrowing of the case list: read the query parameter, pass `businessIds` to the page
   requests, to the requests of the live updates and to the counts of the status line, and show
   the chip. The functions that build these requests take the business id as one more argument;
   the task lists never pass it. Put the texts of the chip, of its close icon and of the empty list
   into the files of every language of `Q-LANGUAGES`.
2. The counts. Often one request counts the header toggle and the status line together, because
   both count the same list. While the list is narrowed they count different lists. So add a
   second request for the status line of the narrowed list, and ask it again whenever the counts of
   the cases are asked again, for example after an update event of a case. The header toggle keeps
   its request without `businessIds`.
3. The lookup in front of it, with the replacement of the address for exactly one case.
4. The end-to-end tests, one per item, against whatever answers the GUI API in the tests of the
   UI repository: the simulator, or the answers the tests give themselves. Either must answer
   `businessIds` as the cockpit does, an exact match, in `POST /workflow` and in
   `POST /workflow/count`. Add that where it is missing, before the tests.

Do not add a menu entry or a search field for this feature. It is an address for other systems.
A user who knows a business id finds it with the search of the case list.

## What can go wrong

- **A redirect loop.** The narrowed list must not run the lookup again after the user closed the
  chip or changed the primary filter. Run the lookup once, when the address with the query
  parameter opens, and again only when the business id in the address changes.
- **The lookup and the first page race.** Do not load the narrowed list before the lookup answered.
  Otherwise the user sees the list for a moment before the case page opens.
- **The primary filter chosen last.** A list often reads the primary filter the user chose last
  only on its first load, and it knows the first load because there was no load before. When the
  list skips that load while the lookup runs, it must still read the primary filter when it loads
  at last. Remember for which list it was read instead of relying on the previous load.
- **The language switch.** With translated paths, the address is replaced with the path of the new
  language. Keep the query parameter, or the narrowing is lost (`NAV-028`).
- **The task tab.** A task opened in a tab of its own (`Q-OWN-WINDOW`) has its own "back to the
  list". It goes back to the list the main window shows, narrowed or not. Do not put the business
  id into the address of the task tab.
