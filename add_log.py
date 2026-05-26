"""Screen for recording equipment allocation logs."""

from datetime import datetime

from app_ui import ScrollableFormScreen, make_button, make_dropdown, make_input, make_label, make_title
from data_services import DATE_FORMAT, has_allocation_conflict, parse_date
from database import load_data, save_data
from theme import DISABLED, ERROR, MUTED, PANEL, SUCCESS, WHITE

SELECT_DEVICE = "Select Device ID"
SELECT_CLIENT = 'Select "Rented To" Client'
DAILY = "Daily Basis"
MONTHLY = "Monthly Contract"


class AddLogScreen(ScrollableFormScreen):
    """Register a device assignment/rental for a date range."""

    def on_enter(self):
        self.clear_form()
        self._build_form()
        self.finish_form_refresh()

    def _build_form(self):
        data = load_data()
        today = datetime.now().strftime(DATE_FORMAT)

        self.layout.add_widget(make_title("Log Deployment Location"))
        self._add_equipment_dropdown(data)
        self._add_term_dropdown()
        self._add_client_dropdown(data)

        self.txt_start_date = make_input("Date (YYYY-MM-DD)", today)
        self.txt_start_date.bind(text=self.sync_daily_dates)
        self.layout.add_widget(self.txt_start_date)

        self.txt_end_date = make_input("End Date (YYYY-MM-DD)", today, disabled=True, color=DISABLED)
        self.layout.add_widget(self.txt_end_date)

        self.lbl_error = make_label("", height=42, font_size=15, color=ERROR)
        self.layout.add_widget(self.lbl_error)

        btn_save = make_button("Save Log Entry", SUCCESS, 54, 16, True)
        btn_save.bind(on_press=self.save_log)
        self.layout.add_widget(btn_save)

        btn_back = make_button("Back to Menu", MUTED, 50, 15)
        btn_back.bind(on_press=lambda instance: setattr(self.manager, "current", "main_menu"))
        self.layout.add_widget(btn_back)

    def _add_equipment_dropdown(self, data):
        equipment_ids = list(data["equipments"].keys())
        self.btn_equip = make_button(SELECT_DEVICE, PANEL, 54, 16)
        self.dropdown_equip = make_dropdown(
            equipment_ids,
            lambda selected: setattr(self.btn_equip, "text", selected),
            disabled_message="No Equipment Profiles Registered",
        )
        self.btn_equip.bind(on_release=self.dropdown_equip.open)
        self.layout.add_widget(self.btn_equip)

    def _add_term_dropdown(self):
        self.btn_term = make_button(DAILY, PANEL, 54, 16)
        self.dropdown_term = make_dropdown([DAILY, MONTHLY], self.toggle_term_state)
        self.btn_term.bind(on_release=self.dropdown_term.open)
        self.layout.add_widget(self.btn_term)

    def _add_client_dropdown(self, data):
        clients = list(data["rented_to_companies"].keys())
        self.btn_client = make_button(SELECT_CLIENT, PANEL, 54, 16)
        self.dropdown_client = make_dropdown(
            clients,
            lambda selected: setattr(self.btn_client, "text", selected),
            disabled_message="No Clients Registered in Directory",
        )
        self.btn_client.bind(on_release=self.dropdown_client.open)
        self.layout.add_widget(self.btn_client)

    def sync_daily_dates(self, instance, text):
        if self.btn_term.text == DAILY:
            self.txt_end_date.text = text

    def toggle_term_state(self, selected_term):
        self.btn_term.text = selected_term

        if selected_term == DAILY:
            self.txt_start_date.hint_text = "Date (YYYY-MM-DD)"
            self.txt_end_date.text = self.txt_start_date.text
            self.txt_end_date.disabled = True
            self.txt_end_date.foreground_color = DISABLED
            return

        self.txt_start_date.hint_text = "Contract Start Date (YYYY-MM-DD)"
        self.txt_end_date.disabled = False
        self.txt_end_date.foreground_color = WHITE

    def save_log(self, instance):
        data = load_data()
        error_message, start_date, end_date = self._validate_form(data)

        if error_message:
            self.lbl_error.text = error_message
            return

        data["logs"].append({
            "equip_id": self.btn_equip.text,
            "client": self.btn_client.text,
            "start_date": start_date.strftime(DATE_FORMAT),
            "end_date": end_date.strftime(DATE_FORMAT),
            "term": self.btn_term.text,
        })
        save_data(data)
        self.manager.current = "main_menu"

    def _validate_form(self, data):
        if self.btn_equip.text == SELECT_DEVICE or self.btn_client.text == SELECT_CLIENT:
            return "Error: Dropdowns must be completely specified.", None, None

        try:
            start_date = parse_date(self.txt_start_date.text)
            end_date = parse_date(self.txt_end_date.text)
        except ValueError:
            return "Error: Input must use YYYY-MM-DD syntax.", None, None

        if start_date > end_date:
            return "Error: Start Date cannot follow End Date.", None, None

        if self.btn_equip.text not in data["equipments"]:
            return "Error: Selected equipment no longer exists.", None, None

        if self.btn_client.text not in data["rented_to_companies"]:
            return "Error: Selected client no longer exists.", None, None

        conflict = has_allocation_conflict(data, self.btn_equip.text, start_date, end_date)
        if conflict:
            return f"Conflict: Already at {conflict.get('client', 'another client')}", None, None

        return "", start_date, end_date
