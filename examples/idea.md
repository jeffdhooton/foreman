# Idea: scheduling API and its consumers

A short prose statement of what to build. `setpoint fleet plan` surveys the
repository first and plans against what it finds, so this file is a proposal,
not a specification — if the survey reports the work already exists, the
command refuses to plan and says NOTHING TO BUILD, which is a success.

---

Add server-side scheduling to the app: a week view that reads real
availability, an endpoint that returns a week's slots for a given resource, and
an admin screen for editing the recurring rules that generate them.

The shared boundary is the week payload. One task owns producing it — the
endpoint and its types — and every consumer reads that shape rather than
inventing its own. Producers must post the concrete shape (route, types, field
names) into the room and get an explicit acceptance before implementing it;
consumers must not start against an unaccepted shape.

Persisted schema and the shared types package are frozen. A task that needs a
change to either posts the request into the room rather than editing the files.

The test command is `npm run check`. Each task should also carry a scoped
command that verifies its own deliverable specifically, so a red repository-wide
gate caused by somebody else's in-flight work does not read as this task's
failure.

Do not open PRs against the trunk beyond one per member branch, and do not
merge anything.
