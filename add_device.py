"""Screen for adding equipment profiles."""

from app_ui import ScrollableFormScreen, make_button, make_dropdown, make_input, make_label, make_title
from database import load_data, save_data
from theme import DISABLED, ERROR, MUTED, PANEL, SUCCESS, WHITE

DEVICE_TYPES = ["GNSS device", "Total Station", "Level", "Drone", "Laser Scanner"]
OWNERSHIP_OPTIONS = ["Owned by me", "Rented from someone else"]
DEFAULT_OWNER = "My Office"
RENTED_OWNER = "Rented from someone else"
SELECT_TYPE = "Select Device Type"
SELECT_OWNER = "Select Device Owner"


class AddEquipmentScreen(ScrollableFormScreen):
    """Create a new equipment/device profile."""

    def on_enter(self):
        self.clear_form()
        self._build_form()
        self.finish_form_refresh()

    def _build_form(self):
        self.layout.add_widget(make_title("Create Equipment Profile"))

        self.txt_id = make_input("Equipment ID (e.g., TS-01)")
        self.layout.add_widget(self.txt_id)

        self.btn_type = make_button(SELECT_TYPE, PANEL, 54, 16)
        self.dropdown_type = make_dropdown(DEVICE_TYPES, lambda selected: setattr(self.btn_type, "text", selected))
        self.btn_type.bind(on_release=self.dropdown_type.open)
        self.layout.add_widget(self.btn_type)

        self.txt_brand = make_input("Brand (e.g., Leica, Sokkia)")
        self.layout.add_widget(self.txt_brand)

        self.txt_model = make_input("Model (e.g., IM 105)")
        self.layout.add_widget(self.txt_model)

        self.txt_sn = make_input("Serial Number (Required for Total Station)")
        self.layout.add_widget(self.txt_sn)

        self.btn_owner = make_button(DEFAULT_OWNER, PANEL, 54, 16)
        self.dropdown_owner = make_dropdown(OWNERSHIP_OPTIONS, self.handle_ownership_change)
        self.btn_owner.bind(on_release=self.dropdown_owner.open)
        self.layout.add_widget(self.btn_owner)

        data = load_data()
        self.btn_supplier = make_button(DEFAULT_OWNER, PANEL, 54, 16)
        self.dropdown_supplier = make_dropdown(
            list(data["device_owners"].keys()),
            lambda selected: setattr(self.btn_supplier, "text", selected),
        )
        self.btn_supplier.bind(on_release=self.dropdown_supplier.open)
        self._set_supplier_enabled(False)
        self.layout.add_widget(self.btn_supplier)

        self.lbl_error = make_label("", height=42, font_size=15, color=ERROR)
        self.layout.add_widget(self.lbl_error)

        btn_save = make_button("Save Profile Entry", SUCCESS, 54, 16, True)
        btn_save.bind(on_press=self.save_equipment)
        self.layout.add_widget(btn_save)

        btn_back = make_button("Cancel", MUTED, 50, 15)
        btn_back.bind(on_press=lambda instance: setattr(self.manager, "current", "main_menu"))
        self.layout.add_widget(btn_back)

    def _set_supplier_enabled(self, enabled):
        self.btn_supplier.disabled = not enabled
        self.btn_supplier.color = WHITE if enabled else DISABLED

    def handle_ownership_change(self, target_status):
        self.btn_owner.text = target_status

        if target_status == DEFAULT_OWNER:
            self.btn_supplier.text = DEFAULT_OWNER
            self._set_supplier_enabled(False)
            return

        self.btn_supplier.text = SELECT_OWNER
        self._set_supplier_enabled(True)

    def save_equipment(self, instance):
        data = load_data()
        equipment_id = self.txt_id.text.strip()
        error_message = self._validate_form(data, equipment_id)

        if error_message:
            self.lbl_error.text = error_message
            return

        data["equipments"][equipment_id] = self._build_equipment_record()
        save_data(data)
        self.manager.current = "main_menu"

    def _validate_form(self, data, equipment_id):
        if not equipment_id:
            return "Error: Equipment ID is required."

        if self.btn_type.text == SELECT_TYPE:
            return "Error: Device type is required."

        if equipment_id in data["equipments"]:
            return "Error: This Equipment ID already exists."

        if self.btn_type.text == "Total Station" and not self.txt_sn.text.strip():
            return "Error: Serial number is required for Total Station."

        if self.btn_owner.text == RENTED_OWNER:
            supplier = self.btn_supplier.text
            if supplier == SELECT_OWNER or supplier not in data["device_owners"]:
                return "Error: Select the real device owner/supplier first."

        return ""

    def _build_equipment_record(self):
        supplier = DEFAULT_OWNER
        if self.btn_owner.text == RENTED_OWNER:
            supplier = self.btn_supplier.text

        return {
            "type": self.btn_type.text,
            "brand": self.txt_brand.text.strip(),
            "model": self.txt_model.text.strip(),
            "serial": self.txt_sn.text.strip(),
            "ownership": self.btn_owner.text,
            "supplier": supplier,
        }
