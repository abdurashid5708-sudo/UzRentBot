from aiogram.fsm.state import State, StatesGroup


class FilterPanelStates(StatesGroup):
    browsing_categories = State()
    selecting_city = State()
    selecting_district = State()
    selecting_complex = State()
    entering_min_price = State()
    entering_max_price = State()
    selecting_rooms = State()
    entering_min_area = State()
    entering_max_area = State()
    selecting_tenant_type = State()
    selecting_amenities = State()
    selecting_status = State()
    viewing_results = State()
