import json
import redis.asyncio as redis
from typing import Optional
from app.models.interview import InterviewSession
from app.models.report import InterviewReport
from app.config import settings
import logging

logger = logging.getLogger(__name__)

class SessionStore:
    """
    Session storage using Redis
    Responsibilities:
    - Store/retrieve interview sessions
    - Store/retrieve generated reports
    - Handle session expiry
    - Provide fast access to active sessions
    """
    def __init__(self):
        self.redis_client = None

    async def connect(self):
        """Initialize Redis connection"""
        if not self.redis_client:
            try:
                self.redis_client = await redis.from_url(
                    settings.REDIS_URL,
                    encoding="utf-8",
                    decode_responses=True
                )
                logger.info("Connected to Redis")
            except Exception as e:
                logger.error(f"Failed to connect to Redis: {e}")
                raise

    async def save(self, session: InterviewSession):
        """
        Save interview session
        Args:
            session: InterviewSession to save
        """
        await self.connect()
        key = f"session:{session.session_id}"
        try:
            session_json = session.json()
            await self.redis_client.set(
                key,
                session_json,
                ex=3600 * 24
            )
            logger.info(f"Session {session.session_id} saved to Redis")
        except Exception as e:
            logger.error(f"Failed to save session {session.session_id}: {e}")
            raise

    async def get(self, session_id: str) -> Optional[InterviewSession]:
        """
        Get interview session
        Args:
            session_id: Session ID to retrieve
        Returns:
            InterviewSession or None if not found
        """
        await self.connect()
        key = f"session:{session_id}"
        try:
            data = await self.redis_client.get(key)
            if data:
                logger.info(f"Session {session_id} retrieved from Redis")
                return InterviewSession.parse_raw(data)
            logger.warning(f"Session {session_id} not found in Redis")
            return None
        except Exception as e:
            logger.error(f"Failed to get session {session_id}: {e}")
            return None

    async def save_report(self, session_id: str, report: InterviewReport):
        """
        Save generated report
        Args:
            session_id: Session ID
            report: InterviewReport to save
        """
        await self.connect()
        key = f"report:{session_id}"
        try:
            report_json = report.json()
            await self.redis_client.set(
                key,
                report_json,
                ex=3600 * 24 * 30
            )
            logger.info(f"Report for session {session_id} saved to Redis")
        except Exception as e:
            logger.error(f"Failed to save report for {session_id}: {e}")
            raise

    async def get_report(self, session_id: str) -> Optional[InterviewReport]:
        """
        Get generated report
        Args:
            session_id: Session ID
        Returns:
            InterviewReport or None if not found
        """
        await self.connect()
        key = f"report:{session_id}"
        try:
            data = await self.redis_client.get(key)
            if data:
                logger.info(f"Report for session {session_id} retrieved from Redis")
                return InterviewReport.parse_raw(data)
            logger.warning(f"Report for session {session_id} not found")
            return None
        except Exception as e:
            logger.error(f"Failed to get report for {session_id}: {e}")
            return None

    async def delete(self, session_id: str):
        """
        Delete session and report
        Args:
            session_id: Session ID to delete
        """
        await self.connect()
        try:
            await self.redis_client.delete(f"session:{session_id}")
            await self.redis_client.delete(f"report:{session_id}")
            logger.info(f"Session {session_id} deleted from Redis")
        except Exception as e:
            logger.error(f"Failed to delete session {session_id}: {e}")

    async def list_active_sessions(self) -> list:
        """
        List all active session IDs
        Returns:
            List of active session IDs
        """
        await self.connect()
        try:
            keys = await self.redis_client.keys("session:*")
            session_ids = [key.replace("session:", "") for key in keys]
            return session_ids
        except Exception as e:
            logger.error(f"Failed to list sessions: {e}")
            return []

    async def close(self):
        """Close Redis connection"""
        if self.redis_client:
            await self.redis_client.close()
            logger.info("Redis connection closed")
