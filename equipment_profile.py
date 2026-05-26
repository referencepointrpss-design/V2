"""Equipment inventory list, profile details, and monthly calendar views."""

import calendar
from datetime import datetime

from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView

from app_ui import ThemedScreen, add_spacer, empty_state, make_button, make_label, make_popup_message, scroll_to_top
from data_services import (
    delete_equipment_and_logs,
    delete_first_matching_log,
    find_log_for_date,
    get_log_end,
    get_log_start,
    get_logs_for_equipment,
)
from database import load_data, save_data
from theme import ACCENT_HEX, DANGER, DANGER_2, MUTED, PANEL, PRIMARY, SUCCESS, SUBTEXT, TEXT


class ViewEquipmentScreen(ThemedScreen):
    """List all equipment profiles."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._build_screen()

    def _build_screen(self):
        self.layout = BoxLayout(
            orientation="vertical",
            padding=(dp(8), dp(2), dp(8), dp(8)),
            spacing=dp(6),
        )
        self.scroll = ScrollView()
        self.list_layout = BoxLayout(orientation="vertical", spacing=dp(10), size_hint_y=None)
        self.list_layout.bind(minimum_height=self.list_layout.setter("height"))
        self.scroll.add_widget(self.list_layout)

        self.layout.add_widget(make_label("Equipment Inventories", height=30, font_size=18, bold=True, color=TEXT))
        self.layout.add_widget(self.scroll)

        back_button = make_button("Back to Menu", MUTED, 50, 15)
        back_button.bind(on_press=lambda instance: setattr(self.manager, "current", "main_menu"))
        self.layout.add_widget(back_button)
        self.add_widget(self.layout)

    def update_list(self):
        self.list_layout.clear_widgets()
        data = load_data()

        if not data["equipments"]:
            self.list_layout.add_widget(empty_state("No equipment profiles registered yet."))
            return

        for equipment_id, info in data["equipments"].items():
            self.list_layout.add_widget(self._make_equipment_row(equipment_id, info))

    def _make_equipment_row(self, equipment_id, info):
        row = BoxLayout(size_hint_y=None, height=dp(78), spacing=dp(8))

        open_button = Button(
            text=f"{equipment_id}\n{info.get('brand', '')} {info.get('model', '')} ({info.get('type', '')})",
            size_hint_x=0.72,
            background_color=PANEL,
            background_normal="",
            halign="left",
            valign="middle",
            font_size=sp(15),
            color=(1, 1, 1, 1),
        )
        open_button.bind(size=open_button.setter("text_size"))
        open_button.bind(on_press=lambda instance, eid=equipment_id: self.open_profile(eid))
        row.add_widget(open_button)

        delete_button = make_button("Delete", DANGER, 78, 15, True)
        delete_button.size_hint_x = 0.28
        delete_button.bind(on_press=lambda instance, eid=equipment_id: self.confirm_delete_equipment_popup(eid))
        row.add_widget(delete_button)
        return row

    def open_profile(self, equipment_id):
        profile = self.manager.get_screen("profile_detail")
        profile.current_view_date = datetime.now()
        profile.setup_profile(equipment_id)
        self.manager.current = "profile_detail"

    def confirm_delete_equipment_popup(self, equipment_id):
        data = load_data()
        log_count = len(get_logs_for_equipment(data, equipment_id))

        popup, content = make_popup_message(
            f"Delete equipment profile:\n[b]{equipment_id}[/b]\n\nThis will also delete {log_count} related log(s).",
            "Confirm Equipment Delete",
            size_hint=(0.90, 0.40),
        )
        self._add_delete_buttons(content, popup, equipment_id)
        popup.open()

    def _add_delete_buttons(self, content, popup, equipment_id):
        buttons = BoxLayout(spacing=dp(10), size_hint_y=None, height=dp(56))
        yes_button = make_button("Delete Equipment", DANGER, 56, 16, True)
        no_button = make_button("Cancel", MUTED, 56, 16)
        buttons.add_widget(yes_button)
        buttons.add_widget(no_button)
        content.add_widget(buttons)

        yes_button.bind(on_press=lambda instance: self._execute_delete(equipment_id, popup))
        no_button.bind(on_press=popup.dismiss)

    def _execute_delete(self, equipment_id, popup):
        data = load_data()
        delete_equipment_and_logs(data, equipment_id)
        save_data(data)
        popup.dismiss()
        self.update_list()


class ProfileDetailScreen(ThemedScreen):
    """Equipment profile with calendar and log actions."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.current_view_date = datetime.now()
        self.active_equip_id = None
        self._build_screen()

    def _build_screen(self):
        self.root_box = BoxLayout(
            orientation="vertical",
            padding=(dp(8), dp(2), dp(8), dp(8)),
            spacing=dp(6),
        )
        self.scroll = ScrollView()
        self.layout = BoxLayout(orientation="vertical", spacing=dp(7), size_hint_y=None)
        self.layout.bind(minimum_height=self.layout.setter("height"))
        self.scroll.add_widget(self.layout)
        self.root_box.add_widget(self.scroll)

        back_button = make_button("Back to Inventories", MUTED, 50, 15)
        back_button.bind(on_press=lambda instance: setattr(self.manager, "current", "view_equip"))
        self.root_box.add_widget(back_button)
        self.add_widget(self.root_box)

    def setup_profile(self, equipment_id):
        self.active_equip_id = equipment_id
        self.layout.clear_widgets()

        data = load_data()
        if equipment_id not in data["equipments"]:
            self.manager.get_screen("view_equip").update_list()
            self.manager.current = "view_equip"
            return

        info = data["equipments"][equipment_id]
        self._add_profile_header(equipment_id, info)
        self._add_calendar_legend()
        self._add_calendar_navigation()
        self._add_calendar_grid(data, equipment_id)

        add_spacer(self.layout)
        scroll_to_top(self.scroll)

    def _add_profile_header(self, equipment_id, info):
        self.layout.add_widget(make_label(f"Equipment: {equipment_id}", height=28, font_size=18, bold=True, color=TEXT))

        info_box = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(124), spacing=dp(5), padding=(dp(8), dp(4)))
        details = (
            f"[b][color={ACCENT_HEX}]Type:[/color][/b] {info.get('type', '')}\n"
            f"[b][color={ACCENT_HEX}]Brand / Model:[/color][/b] {info.get('brand', '')} {info.get('model', '')}\n"
            f"[b][color={ACCENT_HEX}]Serial:[/color][/b] {info.get('serial', '') or '-'}\n"
            f"[b][color={ACCENT_HEX}]Ownership:[/color][/b] {info.get('ownership', '')}\n"
            f"[b][color={ACCENT_HEX}]Supplier:[/color][/b] {info.get('supplier', '')}"
        )
        info_box.add_widget(make_label(details, font_size=15, color=TEXT, markup=True))
        info_box.add_widget(self._make_profile_actions(equipment_id))
        self.layout.add_widget(info_box)

    def _make_profile_actions(self, equipment_id):
        actions = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(54), spacing=dp(8))

        wipe_button = make_button("Wipe History", DANGER, 54, 15, True)
        wipe_button.bind(on_press=lambda instance: self.confirm_wipe_popup(equipment_id))
        actions.add_widget(wipe_button)

        delete_button = make_button("Delete Device", DANGER_2, 54, 15, True)
        delete_button.bind(on_press=lambda instance: self.confirm_delete_equipment_popup(equipment_id))
        actions.add_widget(delete_button)
        return actions

    def _add_calendar_legend(self):
        self.layout.add_widget(make_label(
            "[color=04b368]■ Monthly Contract[/color]     [color=0077ff]■ Daily Basis[/color]",
            height=28,
            font_size=14,
            bold=True,
            color=TEXT,
            markup=True,
        ))

    def _add_calendar_navigation(self):
        navigation = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(54), spacing=dp(8))

        prev_button = make_button("< Prev", PANEL, 54, 15, True)
        prev_button.size_hint_x = 0.28
        prev_button.bind(on_press=self.go_prev_month)
        navigation.add_widget(prev_button)

        self.lbl_month_title = make_label(
            self.current_view_date.strftime("%B %Y"),
            font_size=18,
            bold=True,
            color=TEXT,
            halign="center",
            size_hint_x=0.44,
        )
        navigation.add_widget(self.lbl_month_title)

        next_button = make_button("Next >", PANEL, 54, 15, True)
        next_button.size_hint_x = 0.28
        next_button.bind(on_press=self.go_next_month)
        navigation.add_widget(next_button)
        self.layout.add_widget(navigation)

    def _add_calendar_grid(self, data, equipment_id):
        month_rows = calendar.monthcalendar(self.current_view_date.year, self.current_view_date.month)
        cell_height = dp(44)
        grid = GridLayout(cols=7, spacing=dp(3), size_hint_y=None, row_default_height=cell_height)
        grid.bind(minimum_height=grid.setter("height"))

        for day_name in ["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"]:
            grid.add_widget(make_button(day_name, PANEL, 44, 13, True, disabled=True))

        for week in month_rows:
            for day in week:
                grid.add_widget(self._make_day_cell(data, equipment_id, day, cell_height))

        self.layout.add_widget(grid)

    def _make_day_cell(self, data, equipment_id, day, cell_height):
        if day == 0:
            return Label(text="", size_hint_y=None, height=cell_height)

        cell_date = datetime(self.current_view_date.year, self.current_view_date.month, day)
        log = find_log_for_date(data, equipment_id, cell_date)

        if not log:
            return Button(text=str(day), font_size=sp(14), background_color=PANEL, background_normal="", color=SUBTEXT)

        bg_color = SUCCESS if log.get("term") == "Monthly Contract" else PRIMARY
        short_client = log.get("client", "")[:4]
        button = Button(
            text=f"[b]{day}[/b]\n{short_client}",
            markup=True,
            font_size=sp(12),
            halign="center",
            valign="middle",
            background_color=bg_color,
            background_normal="",
            color=(1, 1, 1, 1),
        )
        button.bind(size=button.setter("text_size"))
        button.bind(on_press=lambda instance, selected_log=log: self.show_log_popup(selected_log))
        return button

    def go_prev_month(self, instance):
        month = self.current_view_date.month - 1
        year = self.current_view_date.year
        if month == 0:
            month = 12
            year -= 1
        self.current_view_date = datetime(year, month, 1)
        self.setup_profile(self.active_equip_id)

    def go_next_month(self, instance):
        month = self.current_view_date.month + 1
        year = self.current_view_date.year
        if month == 13:
            month = 1
            year += 1
        self.current_view_date = datetime(year, month, 1)
        self.setup_profile(self.active_equip_id)

    def confirm_wipe_popup(self, equipment_id):
        popup, content = make_popup_message(
            f"Delete all historical logs for\n[b]{equipment_id}[/b] permanently?",
            "Confirm Action Data Reset",
            size_hint=(0.90, 0.36),
        )
        buttons = self._make_confirm_buttons(
            popup,
            "Wipe Everything",
            lambda instance: self._execute_wipe(equipment_id, popup),
        )
        content.add_widget(buttons)
        popup.open()

    def _execute_wipe(self, equipment_id, popup):
        data = load_data()
        data["logs"] = [log for log in data["logs"] if log.get("equip_id") != equipment_id]
        save_data(data)
        popup.dismiss()
        self.setup_profile(equipment_id)

    def confirm_delete_equipment_popup(self, equipment_id):
        data = load_data()
        log_count = len(get_logs_for_equipment(data, equipment_id))

        popup, content = make_popup_message(
            f"Delete equipment profile:\n[b]{equipment_id}[/b]\n\nThis will also delete {log_count} related log(s).",
            "Confirm Equipment Delete",
            size_hint=(0.90, 0.40),
        )
        buttons = self._make_confirm_buttons(
            popup,
            "Delete Equipment",
            lambda instance: self._execute_delete_equipment(equipment_id, popup),
        )
        content.add_widget(buttons)
        popup.open()

    def _execute_delete_equipment(self, equipment_id, popup):
        data = load_data()
        delete_equipment_and_logs(data, equipment_id)
        save_data(data)
        popup.dismiss()
        self.manager.get_screen("view_equip").update_list()
        self.manager.current = "view_equip"

    def show_log_popup(self, log):
        start = get_log_start(log)
        end = get_log_end(log)
        popup, content = make_popup_message(
            f"[b]Client:[/b] {log.get('client', '')}\n"
            f"[b]Term:[/b] {log.get('term', '')}\n"
            f"[b]From:[/b] {start}\n"
            f"[b]To:[/b] {end}",
            "Allocation Log Details",
            size_hint=(0.90, 0.46),
        )
        buttons = self._make_confirm_buttons(
            popup,
            "Delete This Log",
            lambda instance: self._execute_delete_log(log, popup),
            no_text="Close",
        )
        content.add_widget(buttons)
        popup.open()

    def _execute_delete_log(self, log, popup):
        data = load_data()
        delete_first_matching_log(data, log)
        save_data(data)
        popup.dismiss()
        self.setup_profile(self.active_equip_id)

    @staticmethod
    def _make_confirm_buttons(popup, yes_text, yes_callback, no_text="Cancel"):
        buttons = BoxLayout(spacing=dp(10), size_hint_y=None, height=dp(56))
        yes_button = make_button(yes_text, DANGER, 56, 16, True)
        no_button = make_button(no_text, MUTED, 56, 16)
        yes_button.bind(on_press=yes_callback)
        no_button.bind(on_press=popup.dismiss)
        buttons.add_widget(yes_button)
        buttons.add_widget(no_button)
        return buttons
