"""Reusable Kivy UI helpers used by all screens."""

from kivy.clock import Clock
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.dropdown import DropDown
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.screenmanager import Screen
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput

from theme import BG, INPUT_HINT, PANEL, PANEL_2, SUBTEXT, TEXT, WHITE


def bind_text_size(widget):
    """Let Label/Button text wrap inside its current widget bounds."""
    widget.bind(size=widget.setter("text_size"))
    return widget


def make_label(text="", height=None, font_size=16, bold=False, color=TEXT, markup=False,
               halign="left", valign="middle", **kwargs):
    """Create a consistent label."""
    label = Label(
        text=text,
        font_size=sp(font_size),
        bold=bold,
        color=color,
        markup=markup,
        halign=halign,
        valign=valign,
        **kwargs,
    )
    if height is not None:
        label.size_hint_y = None
        label.height = dp(height)
    return bind_text_size(label)


def make_title(text):
    """Create a standard screen title."""
    return make_label(text, height=30, font_size=18, bold=True, color=TEXT)


def make_button(text, bg=PANEL, height=54, font_size=16, bold=False, color=WHITE, **kwargs):
    """Create a consistent flat button."""
    return Button(
        text=text,
        size_hint_y=None,
        height=dp(height),
        background_color=bg,
        background_normal="",
        font_size=sp(font_size),
        bold=bold,
        color=color,
        **kwargs,
    )


def make_input(hint, text="", disabled=False, color=WHITE):
    """Create a standard one-line text input."""
    return TextInput(
        hint_text=hint,
        text=text,
        multiline=False,
        size_hint_y=None,
        height=dp(50),
        font_size=sp(16),
        background_color=PANEL,
        foreground_color=color,
        hint_text_color=INPUT_HINT,
        disabled=disabled,
        padding=[dp(12), dp(14), dp(12), dp(14)],
    )


def make_dropdown(items, on_select, disabled_message=None):
    """Create a dropdown from text items and bind the selection callback."""
    dropdown = DropDown()

    if not items and disabled_message:
        dropdown.add_widget(make_button(disabled_message, PANEL_2, 52, 15, disabled=True))

    for item in items:
        button = make_button(str(item), PANEL_2, 52, 16)
        button.bind(on_release=lambda btn: dropdown.select(btn.text))
        dropdown.add_widget(button)

    dropdown.bind(on_select=lambda instance, selected: on_select(selected))
    return dropdown


def make_popup_message(text, title, size_hint=(0.90, 0.42)):
    """Create a popup with a centered message and return popup + content layout."""
    content = BoxLayout(orientation="vertical", padding=dp(16), spacing=dp(14))
    message = make_label(
        text,
        font_size=16,
        markup=True,
        halign="center",
        valign="middle",
        color=TEXT,
    )
    content.add_widget(message)
    popup = Popup(title=title, content=content, size_hint=size_hint)
    return popup, content


def add_spacer(layout, height=2):
    """Add a small fixed vertical spacer."""
    layout.add_widget(Label(size_hint_y=None, height=dp(height)))


def scroll_to_top(scroll_view):
    """Schedule a scroll view to return to the top after layout refresh."""
    Clock.schedule_once(lambda dt: setattr(scroll_view, "scroll_y", 1), 0)


class ThemedScreen(Screen):
    """Base screen with the shared dark background."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        with self.canvas.before:
            Color(*BG)
            self._background_rect = Rectangle(size=self.size, pos=self.pos)
        self.bind(size=self._sync_background, pos=self._sync_background)

    def _sync_background(self, instance, value):
        self._background_rect.pos = self.pos
        self._background_rect.size = self.size


class ScrollableFormScreen(ThemedScreen):
    """Base class for screens that contain one vertical scrollable form."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.root_box = BoxLayout(
            orientation="vertical",
            padding=(dp(8), dp(2), dp(8), dp(8)),
            spacing=dp(6),
        )
        self.scroll = ScrollView(size_hint=(1, 1))
        self.layout = BoxLayout(orientation="vertical", spacing=dp(7), size_hint_y=None)
        self.layout.bind(minimum_height=self.layout.setter("height"))
        self.scroll.add_widget(self.layout)
        self.root_box.add_widget(self.scroll)
        self.add_widget(self.root_box)

    def clear_form(self):
        self.layout.clear_widgets()

    def finish_form_refresh(self):
        add_spacer(self.layout)
        scroll_to_top(self.scroll)


def empty_state(text):
    """Create a muted message row for empty lists."""
    return make_label(text, height=60, font_size=16, color=SUBTEXT, halign="center")
