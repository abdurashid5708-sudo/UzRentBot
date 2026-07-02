from aiogram.fsm.state import State, StatesGroup


class BroadcastStates(StatesGroup):
    waiting_message_uz = State()
    waiting_message_ru = State()
    waiting_message_en = State()
    waiting_target = State()
    confirm = State()
