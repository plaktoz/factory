Lens: architect. Challenge structural fitness.

- Does the design serve the stated intent, or a goal the author assumed?
- Does it break the dependency map (openspec/specs/dependencies/spec.md), or does a module import engine.py or api.py?
- Does anything under factory/ reference this repo's docs/, or tie the kit to one machine, OS or harness?
- Does it change a shared contract, a schema in factory/schemas/, or a public signature without naming the decision that allows it?
- Where will it hurt first when a second caller, a crash mid-write, or a concurrent run appears?
