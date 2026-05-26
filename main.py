"""Application entry point for Survey Office Manager."""

__version__ = "0.1.5-clean"

from kivy.config import Config

Config.set("kivy", "exit_on_escape", "0")

from kivy.app import App
from kivy.core.window import Window
from kivy.uix.screenmanager import NoTransition, ScreenManager
from kivy.utils import platform

from add_device import AddEquipmentScreen
from add_log import AddLogScreen
from equipment_profile import ProfileDetailScreen, ViewEquipmentScreen
from menu import MainMenuScreen

APP_TITLE = "Survey Office Manager"
ICON_FILE = "icon.png"

SCREEN_MAIN = "main_menu"
SCREEN_ADD_EQUIPMENT = "add_equip"
SCREEN_ADD_LOG = "add_log"
SCREEN_VIEW_EQUIPMENT = "view_equip"
SCREEN_PROFILE_DETAIL = "profile_detail"
BACK_KEY = 27

Window.softinput_mode = "pan"

if platform == "android":
    try:
        Window.fullscreen = True
    except Exception:
        pass


def enable_android_immersive_mode():
    """Hide Android status/navigation bars so Kivy can use the full screen."""
    if platform != "android":
        return

    try:
        from android.runnable import run_on_ui_thread
        from jnius import autoclass
    except Exception:
        return

    @run_on_ui_thread
    def _hide_bars():
        python_activity = autoclass("org.kivy.android.PythonActivity")
        view = autoclass("android.view.View")
        activity = python_activity.mActivity
        window = activity.getWindow()
        decor_view = window.getDecorView()
        flags = (
            view.SYSTEM_UI_FLAG_FULLSCREEN
            | view.SYSTEM_UI_FLAG_HIDE_NAVIGATION
            | view.SYSTEM_UI_FLAG_IMMERSIVE_STICKY
            | view.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
            | view.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION
            | view.SYSTEM_UI_FLAG_LAYOUT_STABLE
        )
        decor_view.setSystemUiVisibility(flags)

    _hide_bars()


class SurveyApp(App):
    """Main Kivy application."""

    def build(self):
        self.title = APP_TITLE
        self.icon = ICON_FILE
        self.screen_manager = self._build_screen_manager()
        Window.bind(on_keyboard=self._handle_keyboard)
        return self.screen_manager

    @staticmethod
    def _build_screen_manager():
        manager = ScreenManager(transition=NoTransition())
        manager.add_widget(MainMenuScreen(name=SCREEN_MAIN))
        manager.add_widget(AddEquipmentScreen(name=SCREEN_ADD_EQUIPMENT))
        manager.add_widget(AddLogScreen(name=SCREEN_ADD_LOG))
        manager.add_widget(ViewEquipmentScreen(name=SCREEN_VIEW_EQUIPMENT))
        manager.add_widget(ProfileDetailScreen(name=SCREEN_PROFILE_DETAIL))
        return manager

    def on_start(self):
        enable_android_immersive_mode()

    def on_resume(self):
        enable_android_immersive_mode()

    def on_pause(self):
        return True

    def _handle_keyboard(self, window, key, scancode=None, codepoint=None, modifiers=None):
        """Use Android back as internal navigation instead of closing the app."""
        if key != BACK_KEY:
            return False

        current_screen = self.screen_manager.current

        if current_screen == SCREEN_PROFILE_DETAIL:
            self.screen_manager.get_screen(SCREEN_VIEW_EQUIPMENT).update_list()
            self.screen_manager.current = SCREEN_VIEW_EQUIPMENT
        elif current_screen in (SCREEN_ADD_EQUIPMENT, SCREEN_ADD_LOG, SCREEN_VIEW_EQUIPMENT):
            self.screen_manager.current = SCREEN_MAIN

        enable_android_immersive_mode()
        return True


if __name__ == "__main__":
    SurveyApp().run()
