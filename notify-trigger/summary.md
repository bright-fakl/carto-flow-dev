---
title: Notify visual checks on pull_request
description: GitHub blocks pull_request_target in public repositories
kind: pr
pr: 354
url: https://github.com/bright-fakl/carto-flow/pull/354
topic: infra
project: carto-flow
branch: ci/notify-pull-request
base: main
date: 2026-12-20
before: every closed PR gives a run that fails at startup
after: closed PRs notify carto-flow-dev again
inputs: history of the workflow runs
---

```yaml
on:
  # Not pull_request_target, which GitHub blocks in public repositories. PRs from forks get no secret, so
  # the step is skipped for them.
  pull_request:
    types: [closed]
```

Since 2026-12-02 GitHub blocks `pull_request_target` by default in public repositories
([changelog](https://blog.github.com/changelog/2026-11-02-pull_request_target-blocked-by-default-december-2/)).
The notify workflow used it, so it failed at startup for every merged or closed PR, and report pages learned of the
change only at the next scheduled rebuild.

| PR closed | Before | After |
|---|---|---|
| Branch of the repository | run fails at startup | notification sent |
| Branch of a fork | run fails at startup | step skipped, scheduled rebuild picks it up |
| With merge conflicts | run fails at startup | workflow does not run, scheduled rebuild picks it up |

The change has no figures. It is verified by the first run of the workflow, when the PR itself is closed.
