#!/usr/bin/env bash
set -euo pipefail

python3 - <<'PY'
from core.environment import detect_environment, missing_dependencies

report = detect_environment()
print("ANDROID-DEX ENVIRONMENT DIAGNOSTIC")
print("=================================")
for key, value in report.__dict__.items():
    print(f"{key}: {value}")
missing = missing_dependencies(report)
if missing:
    print("\nMissing or unavailable:")
    for item in missing:
        print(f"- {item}")
else:
    print("\nAll Phase 1 dependencies detected.")
PY
