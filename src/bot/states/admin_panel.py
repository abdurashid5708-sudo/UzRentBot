from aiogram.fsm.state import State, StatesGroup


class AdminPanelStates(StatesGroup):
    status_waiting_id = State()
    status_choosing = State()
    report_resolving = State()
    user_search = State()
    user_action = State()
    broadcast_message_uz = State()
    broadcast_message_ru = State()
    broadcast_message_en = State()
    broadcast_confirm = State()
    city_add_name_uz = State()
    city_add_name_ru = State()
    city_add_name_en = State()
    district_add_select_city = State()
    district_add_name_uz = State()
    district_add_name_ru = State()
    district_add_name_en = State()
