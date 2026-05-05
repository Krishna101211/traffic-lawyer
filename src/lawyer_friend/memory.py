import json
import time
from typing import List, Dict, Optional
from dataclasses import dataclass, field, asdict
from .config import config
from .utils import logger


@dataclass
class Message:
    role: str
    content: str
    question_type: str = ""
    timestamp: float = 0.0


@dataclass
class UserProfile:
    language: str = "english"
    user_type: str = "two_wheeler"
    location: str = ""


@dataclass
class ConversationMemory:
    session_id: str = ""
    messages: List[Message] = field(default_factory=list)
    profile: UserProfile = field(default_factory=UserProfile)
    summary: str = ""

    def add_message(self, role: str, content: str, question_type: str = ""):
        self.messages.append(
            Message(
                role=role,
                content=content,
                question_type=question_type,
                timestamp=time.time(),
            )
        )
        self._trim_history()

    def _trim_history(self):
        max_turns = config.memory.max_history_turns
        while len(self.messages) > max_turns * 2:
            self.messages.pop(0)

    def get_recent_history(self, n: int = 0) -> List[Dict[str, str]]:
        if n <= 0:
            n = config.memory.max_history_turns
        recent = self.messages[-(n * 2) :]
        return [{"role": m.role, "content": m.content} for m in recent]

    def get_context_string(self) -> str:
        history = self.get_recent_history()
        if not history:
            return ""
        lines = []
        for msg in history[:-1]:
            role = "User" if msg["role"] == "user" else "Lawyer Friend"
            lines.append(f"{role}: {msg['content']}")
        return "\n".join(lines)

    def get_last_question_type(self) -> str:
        for msg in reversed(self.messages):
            if msg.role == "user" and msg.question_type:
                return msg.question_type
        return ""

    def clear(self):
        self.messages.clear()
        self.summary = ""

    def to_dict(self) -> Dict:
        return {
            "session_id": self.session_id,
            "messages": [
                {"role": m.role, "content": m.content, "question_type": m.question_type}
                for m in self.messages
            ],
            "profile": asdict(self.profile),
            "summary": self.summary,
        }

    @classmethod
    def from_dict(cls, data: Dict) -> "ConversationMemory":
        mem = cls(
            session_id=data.get("session_id", ""),
            summary=data.get("summary", ""),
        )
        profile_data = data.get("profile", {})
        mem.profile = UserProfile(
            language=profile_data.get("language", "english"),
            user_type=profile_data.get("user_type", "two_wheeler"),
            location=profile_data.get("location", ""),
        )
        for msg_data in data.get("messages", []):
            mem.messages.append(
                Message(
                    role=msg_data["role"],
                    content=msg_data["content"],
                    question_type=msg_data.get("question_type", ""),
                    timestamp=msg_data.get("timestamp", 0.0),
                )
            )
        return mem


class _RedisBackend:
    def __init__(self, url: str, ttl: int):
        self._client = None
        self._url = url
        self._ttl = ttl

    def _get_client(self):
        if self._client is None:
            try:
                import redis

                self._client = redis.from_url(self._url, decode_responses=True)
                self._client.ping()
                logger.info(f"Connected to Redis at {self._url}")
            except Exception as e:
                logger.warning(f"Redis unavailable ({e}), falling back to local memory")
                self._client = None
        return self._client

    def get(self, key: str) -> Optional[str]:
        client = self._get_client()
        if client is None:
            return None
        try:
            return client.get(key)
        except Exception as e:
            logger.warning(f"Redis get failed: {e}")
            return None

    def set(self, key: str, value: str, ttl: Optional[int] = None):
        client = self._get_client()
        if client is None:
            return
        try:
            client.setex(key, ttl or self._ttl, value)
        except Exception as e:
            logger.warning(f"Redis set failed: {e}")

    def delete(self, key: str):
        client = self._get_client()
        if client is None:
            return
        try:
            client.delete(key)
        except Exception as e:
            logger.warning(f"Redis delete failed: {e}")

    def is_available(self) -> bool:
        return self._get_client() is not None


class MemoryStore:
    def __init__(self):
        self._local: Dict[str, ConversationMemory] = {}
        if config.memory.backend == "redis":
            self._redis = _RedisBackend(
                config.memory.redis_url, config.memory.session_ttl
            )
        else:
            self._redis = None

    def _redis_key(self, session_id: str) -> str:
        return f"session:{session_id}"

    def get_session(self, session_id: str) -> ConversationMemory:
        if self._redis and self._redis.is_available():
            raw = self._redis.get(self._redis_key(session_id))
            if raw:
                try:
                    return ConversationMemory.from_dict(json.loads(raw))
                except Exception as e:
                    logger.warning(f"Failed to deserialize session: {e}")

        if session_id not in self._local:
            self._local[session_id] = ConversationMemory(session_id=session_id)
        return self._local[session_id]

    def save_session(self, session: ConversationMemory):
        if self._redis and self._redis.is_available():
            try:
                self._redis.set(
                    self._redis_key(session.session_id),
                    json.dumps(session.to_dict()),
                )
            except Exception as e:
                logger.warning(f"Failed to save session to Redis: {e}")

        self._local[session.session_id] = session

    def clear_session(self, session_id: str):
        if self._redis and self._redis.is_available():
            self._redis.delete(self._redis_key(session_id))
        self._local.pop(session_id, None)

    def update_profile(
        self,
        session_id: str,
        language: str = "",
        user_type: str = "",
        location: str = "",
    ):
        session = self.get_session(session_id)
        if language:
            session.profile.language = language
        if user_type:
            session.profile.user_type = user_type
        if location:
            session.profile.location = location
        self.save_session(session)


memory_store = MemoryStore()


def get_session(session_id: str) -> ConversationMemory:
    return memory_store.get_session(session_id)


def save_session(session: ConversationMemory):
    memory_store.save_session(session)


def clear_session(session_id: str):
    memory_store.clear_session(session_id)


def update_profile(
    session_id: str, language: str = "", user_type: str = "", location: str = ""
):
    memory_store.update_profile(session_id, language, user_type, location)
