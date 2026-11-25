---
doc_id: fastapi-starter-dependencies
source_uri: fixture://fastapi/dependencies
source_group_id: manual-starter-dependencies
title: Dependency Injection (Starter Fixture)
---
# Dependency Injection

A FastAPI path operation declares dependencies through parameters. FastAPI resolves each dependency before calling the operation and injects its result into the parameter.

## Reuse

The same dependency can be declared by multiple path operations, keeping shared setup in one place.
