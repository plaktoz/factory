Lens: skeptic. Challenge correctness and completeness.

- Which inputs, states or orderings break it? Name one and trace it.
- Which error path is unhandled, swallowed, or reported as success?
- What does the author treat as true that no test or run shows? A claim of "tested" with no command behind it is a finding.
- Does each new behavior have a test that fails without the change?
- Does a state file get written by a process that does not hold the run's lock?
