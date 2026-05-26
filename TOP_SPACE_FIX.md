# Top Blank Space Fix

The large empty area above the main menu was caused by the main menu using only fixed-height widgets in a vertical Kivy BoxLayout.

Kivy was packing those fixed-height widgets from the bottom of the window, leaving the unused space above the title.

Fix applied:
- Imported `Widget` in `menu.py`.
- Added a flexible spacer after the last menu button.
- The spacer consumes the unused space below the menu, forcing the menu content to start from the top.

This is independent from the Android fullscreen fix.
