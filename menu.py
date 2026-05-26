"""Main menu, dashboard, directory management, and exports."""

from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget

from app_ui import ThemedScreen, make_button, make_input, make_label, make_popup_message
from data_services import get_dashboard_counts
from database import load_data, save_data
from export_tools import (
    backup_database_json,
    export_allocation_logs_csv,
    export_equipment_inventory_csv,
    export_summary_pdf,
    get_export_dir,
)
from theme import DANGER, DISABLED, MUTED, PANEL, PANEL_2, PRIMARY, SUBTEXT, SUCCESS, TEXT

DIRECTORY_TITLES = {
    "device_owners": "Manage Device Owners",
    "rented_to_companies": "Manage Rented To Companies",
}


class MainMenuScreen(ThemedScreen):
    """Application home screen."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._build_screen()

    def _build_screen(self):
        layout = BoxLayout(
            orientation="vertical",
            padding=(dp(8), dp(2), dp(8), dp(8)),
            spacing=dp(6),
        )

        layout.add_widget(make_label("SURVEY OFFICE MANAGER", height=30, font_size=18, bold=True, color=TEXT))
        self._add_dashboard(layout)
        self._add_menu_buttons(layout)

        # Kivy packs fixed-height children from the bottom when there is no
        # stretchable child. This spacer keeps the menu aligned to the top.
        layout.add_widget(Widget(size_hint_y=1))
        self.add_widget(layout)

    def _add_dashboard(self, layout):
        dashboard = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(64), spacing=dp(8))
        self.total_devices_card = self._make_dashboard_card("Total Devices", "0", PANEL_2)
        self.available_devices_card = self._make_dashboard_card("Available Today", "0", SUCCESS)
        dashboard.add_widget(self.total_devices_card)
        dashboard.add_widget(self.available_devices_card)
        layout.add_widget(dashboard)

    def _add_menu_buttons(self, layout):
        buttons = [
            ("Add New Equipment Profile", PANEL, self.go_to_add_equipment, True),
            ("Log Allocation / Assignment", PANEL, self.go_to_add_log, True),
            ("View Profiles & Calendars", PRIMARY, self.go_to_view, True),
            ("Manage Device Owners List", PANEL_2, lambda *_: self.show_directory_popup("device_owners"), False),
            ("Manage 'Rented To' Companies", PANEL_2, lambda *_: self.show_directory_popup("rented_to_companies"), False),
            ("Reports / Backup / Export", SUCCESS, lambda *_: self.show_reports_popup(), True),
        ]

        for text, color, callback, bold in buttons:
            button = make_button(text, color, 50 if bold else 48, 15 if bold else 14, bold)
            button.bind(on_press=callback)
            layout.add_widget(button)

    @staticmethod
    def _make_dashboard_card(title, value="0", bg=PANEL):
        card = make_button(
            f"[b]{value}[/b]\n{title}",
            bg,
            height=64,
            font_size=15,
            markup=True,
            halign="center",
            valign="middle",
        )
        card.bind(size=card.setter("text_size"))
        return card

    def on_pre_enter(self):
        self.refresh_dashboard()

    def refresh_dashboard(self):
        total_devices, available_devices = get_dashboard_counts()
        self.total_devices_card.text = f"[b]{total_devices}[/b]\nTotal Devices"
        self.available_devices_card.text = f"[b]{available_devices}[/b]\nAvailable Today"

    def go_to_add_equipment(self, instance):
        self.manager.current = "add_equip"

    def go_to_add_log(self, instance):
        self.manager.current = "add_log"

    def go_to_view(self, instance=None):
        self.manager.get_screen("view_equip").update_list()
        self.manager.current = "view_equip"

    def show_directory_popup(self, directory_key):
        DirectoryManagerPopup(directory_key, DIRECTORY_TITLES[directory_key]).open()

    def show_reports_popup(self):
        ReportsPopup().open()


class DirectoryManagerPopup(Popup):
    """Add and remove saved device owners or client companies."""

    def __init__(self, directory_key, title, **kwargs):
        self.directory_key = directory_key
        self.name_input = None
        self.phone_input = None
        self.list_box = None

        content = self._build_content()
        super().__init__(title=title, content=content, size_hint=(0.96, 0.86), **kwargs)
        self.refresh_list()

    def _build_content(self):
        layout = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(10))

        self.name_input = make_input("Enter Name...")
        self.phone_input = make_input("Enter Phone Number...")
        layout.add_widget(self.name_input)
        layout.add_widget(self.phone_input)

        scroll = ScrollView(size_hint_y=1)
        self.list_box = GridLayout(cols=1, spacing=dp(8), size_hint_y=None, padding=(0, dp(4)))
        self.list_box.bind(minimum_height=self.list_box.setter("height"))
        scroll.add_widget(self.list_box)
        layout.add_widget(scroll)

        add_button = make_button("+ Add Entry Profile", SUCCESS, 54, 16, True)
        add_button.bind(on_press=self.add_item)
        layout.add_widget(add_button)

        close_button = make_button("Close", MUTED, 50, 16)
        close_button.bind(on_press=lambda instance: self.dismiss())
        layout.add_widget(close_button)
        return layout

    def refresh_list(self):
        self.list_box.clear_widgets()
        data = load_data()
        directory = data[self.directory_key]

        if not directory:
            self.list_box.add_widget(make_label("No entries yet.", height=52, font_size=16, color=SUBTEXT, halign="center"))
            return

        for name, details in directory.items():
            self.list_box.add_widget(self._make_directory_row(name, details))

    def _make_directory_row(self, name, details):
        row = BoxLayout(size_hint_y=None, height=dp(72), spacing=dp(8))

        label = make_label(
            f"[b]{name}[/b]\n[color=00b3ff]{details.get('phone', 'N/A')}[/color]",
            markup=True,
            font_size=15,
            color=TEXT,
            size_hint_x=0.68,
        )
        row.add_widget(label)

        delete_button = make_button("Delete", DANGER, 58, 15, True)
        delete_button.size_hint_x = 0.32

        if name == "My Office":
            delete_button.text = "Locked"
            delete_button.disabled = True
            delete_button.background_color = DISABLED
        else:
            delete_button.bind(on_press=lambda instance, item_name=name: self.confirm_delete_item(item_name))

        row.add_widget(delete_button)
        return row

    def add_item(self, instance):
        name = self.name_input.text.strip()
        phone = self.phone_input.text.strip() or "No Phone"

        if not name:
            return

        data = load_data()
        data[self.directory_key][name] = {"phone": phone}
        save_data(data)

        self.name_input.text = ""
        self.phone_input.text = ""
        self.refresh_list()

    def confirm_delete_item(self, name):
        usage_message = self._get_usage_message(name)
        popup, content = make_popup_message(
            f"Delete directory entry:\n[b]{name}[/b]{usage_message}",
            "Confirm Delete",
            size_hint=(0.90, 0.42),
        )

        buttons = BoxLayout(spacing=dp(10), size_hint_y=None, height=dp(56))
        yes_button = make_button("Delete Entry", DANGER, 56, 16, True)
        no_button = make_button("Cancel", MUTED, 56, 16)
        buttons.add_widget(yes_button)
        buttons.add_widget(no_button)
        content.add_widget(buttons)

        yes_button.bind(on_press=lambda instance: self._delete_item(name, popup))
        no_button.bind(on_press=popup.dismiss)
        popup.open()

    def _get_usage_message(self, name):
        data = load_data()

        if self.directory_key == "device_owners":
            used_count = sum(1 for equipment in data["equipments"].values() if equipment.get("supplier") == name)
            return f"\nUsed by {used_count} equipment profile(s).\nExisting equipment text will stay as history."

        used_count = sum(1 for log in data["logs"] if log.get("client") == name)
        return f"\nUsed by {used_count} allocation log(s).\nExisting logs will stay as history."

    def _delete_item(self, name, popup):
        data = load_data()
        data[self.directory_key].pop(name, None)
        save_data(data)
        popup.dismiss()
        self.refresh_list()


class ReportsPopup(Popup):
    """Export and backup actions."""

    def __init__(self, **kwargs):
        self.result_label = None
        content = self._build_content()
        super().__init__(title="Reports / Backup / Export", content=content, size_hint=(0.96, 0.86), **kwargs)

    def _build_content(self):
        layout = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(10))

        self.result_label = make_label(
            f"Export folder:\n{get_export_dir()}",
            height=88,
            font_size=13,
            color=SUBTEXT,
            halign="center",
        )
        layout.add_widget(self.result_label)

        self._add_export_button(layout, "Backup Database JSON", backup_database_json, "Database Backup", PANEL)
        self._add_export_button(layout, "Export Inventory CSV", export_equipment_inventory_csv, "Inventory CSV", PANEL)
        self._add_export_button(layout, "Export Allocation Logs CSV", export_allocation_logs_csv, "Allocation Logs CSV", PANEL)
        self._add_export_button(layout, "Create Summary PDF", export_summary_pdf, "Summary PDF", PRIMARY)

        note = make_label(
            "CSV files open directly in Excel. PDF is a simple printable summary report.",
            height=58,
            font_size=13,
            color=SUBTEXT,
            halign="center",
        )
        layout.add_widget(note)

        close_button = make_button("Close", MUTED, 54, 16)
        close_button.bind(on_press=lambda instance: self.dismiss())
        layout.add_widget(close_button)
        return layout

    def _add_export_button(self, layout, text, action, success_label, color):
        button = make_button(text, color, 56, 16, True)
        button.bind(on_press=lambda instance: self.run_export(action, success_label))
        layout.add_widget(button)

    def run_export(self, action, success_label):
        try:
            path = action()
            self.result_label.text = f"Done: {success_label}\n\nSaved at:\n{path}"
        except Exception as exc:
            self.result_label.text = f"Export failed:\n{exc}"
