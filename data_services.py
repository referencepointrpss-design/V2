"""Business rules and date helpers for equipment allocation."""

from datetime import datetime

from database import load_data

DATE_FORMAT = "%Y-%m-%d"


def parse_date(value):
    """Parse a YYYY-MM-DD string and return a datetime object."""
    return datetime.strptime(str(value).strip(), DATE_FORMAT)


def today_date():
    """Return today's date without time."""
    return datetime.now().date()


def get_log_start(log):
    """Return the stored start date string for old and new log formats."""
    return log.get("start_date", log.get("date", ""))


def get_log_end(log):
    """Return the stored end date string for old and new log formats."""
    start = get_log_start(log)
    return log.get("end_date", start)


def log_date_range(log):
    """Return start/end datetimes for a log, or raise ValueError if invalid."""
    return parse_date(get_log_start(log)), parse_date(get_log_end(log))


def ranges_overlap(start_a, end_a, start_b, end_b):
    """Return True if two inclusive date ranges overlap."""
    return not (end_a < start_b or start_a > end_b)


def is_log_active_on_date(log, target_date):
    """Return True when an allocation log blocks a device on target_date."""
    try:
        start_dt, end_dt = log_date_range(log)
        return start_dt.date() <= target_date <= end_dt.date()
    except Exception:
        return False


def get_logs_for_equipment(data, equip_id):
    """Return all logs related to one equipment ID."""
    return [log for log in data.get("logs", []) if log.get("equip_id") == equip_id]


def find_log_for_date(data, equip_id, target_dt):
    """Find the first log covering target_dt for a specific equipment ID."""
    for log in get_logs_for_equipment(data, equip_id):
        try:
            start_dt, end_dt = log_date_range(log)
            if start_dt <= target_dt <= end_dt:
                return log
        except Exception:
            continue
    return None


def has_allocation_conflict(data, equip_id, new_start, new_end):
    """Return the conflicting log if a new allocation overlaps an old one."""
    for log in get_logs_for_equipment(data, equip_id):
        try:
            existing_start, existing_end = log_date_range(log)
            if ranges_overlap(new_start, new_end, existing_start, existing_end):
                return log
        except Exception:
            continue
    return None


def delete_equipment_and_logs(data, equip_id):
    """Remove an equipment profile and all related logs from a data dictionary."""
    data.get("equipments", {}).pop(equip_id, None)
    data["logs"] = [log for log in data.get("logs", []) if log.get("equip_id") != equip_id]
    return data


def delete_first_matching_log(data, target_log):
    """Delete one log matching the visible details of target_log."""
    deleted = False
    new_logs = []

    target_start = get_log_start(target_log)
    target_end = get_log_end(target_log)

    for log in data.get("logs", []):
        same_log = (
            log.get("equip_id") == target_log.get("equip_id")
            and log.get("client") == target_log.get("client")
            and log.get("term") == target_log.get("term")
            and get_log_start(log) == target_start
            and get_log_end(log) == target_end
        )

        if same_log and not deleted:
            deleted = True
            continue

        new_logs.append(log)

    data["logs"] = new_logs
    return data


def get_dashboard_counts():
    """Calculate total and available equipment counts for today."""
    data = load_data()
    equipments = data.get("equipments", {})
    busy_devices = {
        log.get("equip_id")
        for log in data.get("logs", [])
        if log.get("equip_id") in equipments and is_log_active_on_date(log, today_date())
    }
    return len(equipments), max(len(equipments) - len(busy_devices), 0)
