# Clean Code Refactor Notes

This version keeps the same app behavior and focuses on maintainability.

## What changed

- Centralized colors and visual constants in `theme.py`.
- Centralized reusable Kivy widgets and base screen classes in `app_ui.py`.
- Moved date/allocation business logic to `data_services.py`.
- Reduced duplicated button/input/dropdown code across screens.
- Split validation and record creation into smaller functions.
- Removed repeated directory-popup code and made it easier to maintain.
- Updated `prebuild_check.py` to validate the new clean-code modules.
- Added a working GitHub Actions workflow with Java 17 and APK artifact upload.
- Set `android.archs = arm64-v8a` for smaller/faster APK builds.

## Build

Local/WSL:

```bash
python3 prebuild_check.py
buildozer -v android debug
```

GitHub Actions:

```text
Actions -> Build Android APK -> Run workflow
```
