import uuid
import factory
from factory.fuzzy import FuzzyChoice, FuzzyInteger, FuzzyDecimal
from datetime import datetime, timezone
from src.models.user import User
from src.models.city import City
from src.models.district import District
from src.models.complex import ApartmentComplex
from src.models.apartment import Apartment
from src.models.photo import ApartmentPhoto
from src.models.favorite import Favorite
from src.models.saved_search import SavedSearch
from src.models.search_history import SearchHistory
from src.models.notification import Notification
from src.models.broadcast import Broadcast
from src.models.report import Report
from src.models.promotion import PaidPromotion
from src.models.admin_log import AdminLog
from src.models.feedback import Feedback
from src.models.language_string import LanguageString
from src.models.api_key import ApiKey


class BaseFactory(factory.Factory):
    class Meta:
        abstract = True

    @classmethod
    def _create(cls, model_class, *args, **kwargs):
        session = kwargs.pop("session", None)
        obj = model_class(**kwargs)
        if session:
            session.add(obj)
        return obj


class UserFactory(BaseFactory):
    class Meta:
        model = User

    telegram_id = factory.Sequence(lambda n: 100000000 + n)
    username = factory.Sequence(lambda n: f"user_{n}")
    first_name = factory.Faker("first_name")
    last_name = factory.Faker("last_name")
    language_code = FuzzyChoice(["uz", "ru", "en"])
    phone = FuzzyChoice(["+998901234567", "+998931234567", None])
    is_admin = False
    is_active = True
    is_blocked = False
    search_count = 0
    last_activity_at = factory.LazyFunction(lambda: datetime.now(timezone.utc))


class CityFactory(BaseFactory):
    class Meta:
        model = City

    id = factory.Sequence(lambda n: n + 1)
    name_uz = factory.Sequence(lambda n: f"Shahar {n}")
    name_ru = factory.Sequence(lambda n: f"Город {n}")
    name_en = factory.Sequence(lambda n: f"City {n}")
    is_active = True
    sort_order = 0


class DistrictFactory(BaseFactory):
    class Meta:
        model = District

    id = factory.Sequence(lambda n: n + 1)
    city_id = 1
    name_uz = factory.Sequence(lambda n: f"Tuman {n}")
    name_ru = factory.Sequence(lambda n: f"Район {n}")
    name_en = factory.Sequence(lambda n: f"District {n}")
    is_active = True
    sort_order = 0


class ApartmentComplexFactory(BaseFactory):
    class Meta:
        model = ApartmentComplex

    name = factory.Sequence(lambda n: f"Complex {n}")
    city_id = 1
    district_id = 1
    latitude = FuzzyDecimal(41.0, 42.0)
    longitude = FuzzyDecimal(69.0, 70.0)
    is_active = True


class ApartmentFactory(BaseFactory):
    class Meta:
        model = Apartment

    id = factory.LazyFunction(uuid.uuid4)
    title_uz = factory.Faker("sentence", nb_words=3)
    title_ru = factory.Faker("sentence", nb_words=3)
    title_en = factory.Faker("sentence", nb_words=3)
    description_uz = factory.Faker("paragraph")
    description_ru = factory.Faker("paragraph")
    description_en = factory.Faker("paragraph")
    price = FuzzyDecimal(3000000, 15000000, precision=2)
    currency = "UZS"
    city_id = 1
    district_id = 1
    complex_id = None
    address = factory.Faker("street_address")
    latitude = FuzzyDecimal(41.0, 42.0)
    longitude = FuzzyDecimal(69.0, 70.0)
    rooms = FuzzyInteger(1, 5)
    bathrooms = 1
    area = FuzzyDecimal(30, 150, precision=1)
    floor = FuzzyInteger(1, 20)
    total_floors = FuzzyInteger(5, 25)
    building_type = FuzzyChoice(["panel", "brick", "monolithic", None])
    condition = FuzzyChoice(["euro", "standard", "renovation", None])
    renovation_year = None
    bathroom_type = FuzzyChoice(["separate", "combined", None])
    has_balcony = FuzzyChoice([True, False])
    balcony_type = None
    near_metro = FuzzyChoice([True, False])
    metro_station = None
    has_gas = True
    heating_type = FuzzyChoice(["central", "autonomous", None])
    water_heater_type = FuzzyChoice(["gas", "electric", None])
    is_furnished = FuzzyChoice([True, False])
    has_internet = FuzzyChoice([True, False])
    has_wifi = FuzzyChoice([True, False])
    has_tv = FuzzyChoice([True, False])
    has_washing_machine = FuzzyChoice([True, False])
    has_air_conditioner = FuzzyChoice([True, False])
    ac_count = 0
    has_heating = True
    has_parking = FuzzyChoice([True, False])
    parking_type = FuzzyChoice(["underground", "ground", None])
    has_elevator = FuzzyChoice([True, False])
    has_kitchen = FuzzyChoice([True, False])
    has_kitchen_furniture = FuzzyChoice([True, False])
    smoking_allowed = FuzzyChoice([True, False])
    pets_allowed = FuzzyChoice([True, False])
    pet_types = None
    tenant_type = FuzzyChoice(["family", "students", "girls", "boys", "anyone"])
    min_rental_period = "any"
    entry_type = None
    status = "active"
    is_premium = FuzzyChoice([True, False])
    is_verified = FuzzyChoice([True, False])
    is_pinned = False
    views_count = 0
    favorites_count = 0
    shares_count = 0
    reports_count = 0
    owner_name = factory.Faker("name")
    owner_phone = "+998901234567"
    owner_telegram = factory.Sequence(lambda n: f"owner_{n}")
    admin_notes = None
    search_vector = None
    published_at = factory.LazyFunction(lambda: datetime.now(timezone.utc))


class ApartmentPhotoFactory(BaseFactory):
    class Meta:
        model = ApartmentPhoto

    id = factory.LazyFunction(uuid.uuid4)
    apartment_id = factory.LazyFunction(uuid.uuid4)
    telegram_file_id = factory.Sequence(lambda n: f"AgAD{ n }")
    telegram_file_unique_id = factory.Sequence(lambda n: f"unique_{ n }")
    s3_url = None
    s3_key = None
    file_size = FuzzyInteger(10000, 500000)
    width = FuzzyInteger(800, 4000)
    height = FuzzyInteger(600, 3000)
    sort_order = 0
    is_main = False


class FavoriteFactory(BaseFactory):
    class Meta:
        model = Favorite

    user_id = 100000000
    apartment_id = factory.LazyFunction(uuid.uuid4)
    created_at = factory.LazyFunction(lambda: datetime.now(timezone.utc))


class SavedSearchFactory(BaseFactory):
    class Meta:
        model = SavedSearch

    id = factory.LazyFunction(uuid.uuid4)
    user_id = 100000000
    name = factory.Sequence(lambda n: f"Search {n}")
    filters = {"city_id": 1, "min_price": 3000000, "max_price": 10000000}
    notify_on_new = False
    last_notified_at = None


class SearchHistoryFactory(BaseFactory):
    class Meta:
        model = SearchHistory

    id = factory.LazyFunction(uuid.uuid4)
    user_id = 100000000
    filters = {"city_id": 1, "rooms": 2}
    results_count = FuzzyInteger(0, 100)


class NotificationFactory(BaseFactory):
    class Meta:
        model = Notification

    id = factory.LazyFunction(uuid.uuid4)
    user_id = 100000000
    type = FuzzyChoice(["new_apartment", "price_change", "system"])
    title_uz = "Yangi e'lon"
    title_ru = "Новое объявление"
    title_en = "New listing"
    body_uz = factory.Faker("sentence")
    body_ru = factory.Faker("sentence")
    body_en = factory.Faker("sentence")
    data = None
    is_read = False
    telegram_message_id = None


class BroadcastFactory(BaseFactory):
    class Meta:
        model = Broadcast

    id = factory.LazyFunction(uuid.uuid4)
    admin_id = 100000000
    message_uz = "UZ test"
    message_ru = "RU test"
    message_en = "EN test"
    photo_s3_url = None
    target_filter = None
    sent_count = 0
    failed_count = 0
    total_count = 0
    status = "draft"
    scheduled_for = None


class ReportFactory(BaseFactory):
    class Meta:
        model = Report

    id = factory.LazyFunction(uuid.uuid4)
    user_id = 100000000
    apartment_id = factory.LazyFunction(uuid.uuid4)
    reason = FuzzyChoice(["fake", "wrong_price", "no_answer", "other"])
    description = factory.Faker("sentence")
    status = "pending"
    resolved_by = None
    admin_notes = None


class PaidPromotionFactory(BaseFactory):
    class Meta:
        model = PaidPromotion

    id = factory.LazyFunction(uuid.uuid4)
    apartment_id = factory.LazyFunction(uuid.uuid4)
    type = "premium"
    start_date = factory.LazyFunction(lambda: datetime.now(timezone.utc))
    end_date = factory.LazyFunction(lambda: datetime.now(timezone.utc))
    amount = FuzzyDecimal(50000, 500000)
    currency = "UZS"
    payment_status = "pending"
    payment_provider = None
    transaction_id = None


class AdminLogFactory(BaseFactory):
    class Meta:
        model = AdminLog

    id = factory.LazyFunction(uuid.uuid4)
    admin_id = 100000000
    action = FuzzyChoice(["create", "update", "delete", "login"])
    entity_type = FuzzyChoice(["apartment", "user", "broadcast"])
    entity_id = None
    details = None
    ip_address = None


class FeedbackFactory(BaseFactory):
    class Meta:
        model = Feedback

    id = factory.LazyFunction(uuid.uuid4)
    user_id = 100000000
    message = factory.Faker("paragraph")
    rating = FuzzyInteger(1, 5)
    status = "new"
    admin_reply = None


class LanguageStringFactory(BaseFactory):
    class Meta:
        model = LanguageString

    key = factory.Sequence(lambda n: f"key.{n}")
    uz = factory.Faker("word")
    ru = factory.Faker("word")
    en = factory.Faker("word")


class ApiKeyFactory(BaseFactory):
    class Meta:
        model = ApiKey

    id = factory.LazyFunction(uuid.uuid4)
    user_id = 100000000
    name = factory.Sequence(lambda n: f"API Key {n}")
    key_hash = factory.Sequence(lambda n: f"hash_{ n }")
    permissions = {"read": True, "write": False}
    is_active = True
    last_used_at = None
    expires_at = None
