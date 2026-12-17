"""MongoDB Atlas async connection manager using PyMongo AsyncMongoClient."""

import logging
from typing import Optional

import certifi
from pymongo import AsyncMongoClient
from pymongo.asynchronous.collection import AsyncCollection
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import PyMongoError

from app.core.config import Settings

logger = logging.getLogger("shyft_studio.database")

# Planned MongoDB collections for future phases (no business logic implemented yet)
PLANNED_COLLECTIONS: tuple[str, ...] = (
    "businesses",
    "conversations",
    "business_profiles",
    "websites",
    "published_sites",
    "media_assets",
    "asset_generation_jobs",
    "users",
    "revoked_tokens",
)


class MongoDBManager:
    """Manages the AsyncMongoClient lifecycle and database references."""

    def __init__(self) -> None:
        self._client: Optional[AsyncMongoClient] = None
        self._database_name: str = "shyft_studio"
        self._is_configured: bool = False

    @property
    def is_configured(self) -> bool:
        """Return whether a MongoDB URI is configured."""
        return self._is_configured

    @property
    def client(self) -> Optional[AsyncMongoClient]:
        """Return the active AsyncMongoClient instance if initialized."""
        return self._client

    @property
    def database_name(self) -> str:
        """Return the configured database name."""
        return self._database_name

    async def connect(self, settings: Settings) -> None:
        """Initialize the MongoDB async client if MONGODB_URI is provided."""
        self._database_name = settings.DATABASE_NAME
        self._is_configured = settings.is_mongodb_configured

        if not self._is_configured:
            logger.warning(
                "MONGODB_URI is not configured. API will start without a database connection."
            )
            return

        client_kwargs: dict = {
            "serverSelectionTimeoutMS": settings.MONGODB_SERVER_SELECTION_TIMEOUT_MS,
        }
        # Supply certifi CA bundle for TLS/Atlas SRV connections
        if settings.MONGODB_URI.startswith("mongodb+srv://") or "tls=true" in settings.MONGODB_URI.lower():
            client_kwargs["tlsCAFile"] = certifi.where()

        try:
            self._client = AsyncMongoClient(settings.MONGODB_URI, **client_kwargs)
            await self._client.admin.command("ping")
            from app.models.asset import (
                MEDIA_ASSETS_COLLECTION,
                ensure_asset_indexes,
            )
            from app.models.business import (
                BUSINESSES_COLLECTION,
                ensure_business_indexes,
            )
            from app.models.business_profile import (
                BUSINESS_PROFILES_COLLECTION,
                ensure_business_profile_indexes,
            )
            from app.models.conversation import (
                CONVERSATIONS_COLLECTION,
                ensure_conversation_indexes,
            )
            from app.models.generation_job import (
                ASSET_GENERATION_JOBS_COLLECTION,
                ensure_generation_job_indexes,
            )
            from app.models.publishing import (
                PUBLISHED_SITES_COLLECTION,
                WEBSITE_PUBLICATIONS_COLLECTION,
                ensure_publishing_indexes,
            )
            from app.models.user import (
                REVOKED_TOKENS_COLLECTION,
                USERS_COLLECTION,
                ensure_user_indexes,
            )
            from app.models.website import (
                WEBSITES_COLLECTION,
                ensure_website_indexes,
            )

            await ensure_user_indexes(
                self.get_collection(USERS_COLLECTION),
                self.get_collection(REVOKED_TOKENS_COLLECTION),
            )
            await ensure_business_indexes(self.get_collection(BUSINESSES_COLLECTION))
            await ensure_conversation_indexes(self.get_collection(CONVERSATIONS_COLLECTION))
            await ensure_business_profile_indexes(
                self.get_collection(BUSINESS_PROFILES_COLLECTION)
            )
            await ensure_website_indexes(self.get_collection(WEBSITES_COLLECTION))
            await ensure_asset_indexes(self.get_collection(MEDIA_ASSETS_COLLECTION))
            await ensure_generation_job_indexes(
                self.get_collection(ASSET_GENERATION_JOBS_COLLECTION)
            )
            await ensure_publishing_indexes(
                self.get_collection(WEBSITE_PUBLICATIONS_COLLECTION),
                self.get_collection(PUBLISHED_SITES_COLLECTION),
            )
            logger.info(
                "Connected to MongoDB database '%s'.",
                self._database_name,
            )
        except PyMongoError as exc:
            # Keep client reference or reset cleanly so health checks report disconnected accurately
            logger.warning(
                "MongoDB initial ping failed (API will still start): %s",
                exc.__class__.__name__,
            )

    async def close(self) -> None:
        """Close the MongoDB client connection cleanly."""
        if self._client is not None:
            await self._client.close()
            self._client = None
            logger.info("MongoDB connection closed.")

    def get_database(self) -> AsyncDatabase:
        """Return the configured AsyncDatabase instance."""
        if self._client is None:
            raise RuntimeError("MongoDB client is not initialized.")
        return self._client[self._database_name]

    def get_collection(self, collection_name: str) -> AsyncCollection:
        """Return an AsyncCollection from the configured database."""
        return self.get_database()[collection_name]

    async def ping(self) -> bool:
        """Execute a MongoDB ping command and return True if reachable."""
        if self._client is None:
            return False
        await self._client.admin.command("ping")
        return True


mongodb_manager = MongoDBManager()
