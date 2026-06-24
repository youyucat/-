# Training Boundary Design

## Goal

Define the correct boundary between the embedded AI toolchain V1 kernel and task-specific model training workflows.

## Decision

Model training is not part of the V1 kernel.

The V1 kernel remains responsible for:

- project inspection and intake
- governed code generation and review
- build, flash, verify, diagnose, and repair orchestration
- acceptance artifact persistence
- deployment-time compatibility checks for model-driven features

Training remains a project-side capability because it is not universally automatable across embedded domains.

## Why Training Stays Outside The Kernel

Training workflows are strongly coupled to:

- input modality such as RGB image, thermal image, audio, IMU, or time series
- labeling policy and class taxonomy
- preprocessing and normalization strategy
- model family and export target
- memory, latency, and accuracy tradeoffs specific to the deployment target

A built-in "generic trainer" would create false promises and unstable abstractions. That would reduce rigor instead of improving it.

## Required Kernel Contract

The kernel should consume training outputs through a stable project artifact contract rather than running training itself.

Recommended artifact set:

- model artifact such as `.tflite`, `esp-dl` export, or another deployment-ready binary
- labels manifest
- preprocessing and normalization metadata
- evaluation metrics
- deployment constraints such as RAM, flash, input shape, quantization, and expected runtime

## Project-Side Extension Path

If a project needs training automation, it should be implemented as one of:

- a project-local recipe
- a plugin
- a skill
- an external pipeline

The extension is acceptable only if it emits the stable handoff artifacts required by the kernel.

## V1 Implication

V1 should support model-driven embedded features by validating and deploying model artifacts, but it should not treat dataset creation or model training as part of the universal callable toolchain core.
