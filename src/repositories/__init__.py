from .base import BaseRepository
from .user_repo import UserRepository
from .apartment_repo import ApartmentRepository
from .photo_repo import PhotoRepository
from .favorite_repo import FavoriteRepository
from .search_repo import SearchRepository

__all__ = [
    "BaseRepository", "UserRepository", "ApartmentRepository",
    "PhotoRepository", "FavoriteRepository", "SearchRepository",
]
