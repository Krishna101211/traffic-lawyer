import os
from dataclasses import dataclass, field
from typing import List
from dotenv import load_dotenv

load_dotenv()


@dataclass
class LLMConfig:
    primary_model: str = "llama-3.3-70b-versatile"
    fallback_models: List[str] = field(
        default_factory=lambda: [
            "llama-3.1-8b-instant",
            "mixtral-8x7b-32768",
        ]
    )
    temperature: float = 0.0
    max_retries: int = 5
    timeout: int = 60
    max_tokens: int = 2048


@dataclass
class EmbeddingConfig:
    model_name: str = "BAAI/bge-large-en-v1.5"
    reranker_model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    encode_kwargs: dict = field(
        default_factory=lambda: {
            "normalize_embeddings": True,
        }
    )


@dataclass
class RetrieverConfig:
    vector_k: int = 8
    bm25_k: int = 8
    final_k: int = 6
    child_chunk_size: int = 400
    child_chunk_overlap: int = 80
    parent_chunk_size: int = 1200
    parent_chunk_overlap: int = 200
    similarity_threshold: float = 0.3
    rerank_top_k: int = 5
    enable_parent_child: bool = True
    enable_metadata_filter: bool = True


@dataclass
class MemoryConfig:
    max_history_turns: int = 5
    summary_max_tokens: int = 200
    backend: str = os.getenv("MEMORY_BACKEND", "redis")
    redis_url: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    session_ttl: int = 86400


@dataclass
class CacheConfig:
    enabled: bool = True
    similarity_threshold: float = 0.95
    ttl_seconds: int = 3600
    max_entries: int = 500
    backend: str = os.getenv("CACHE_BACKEND", "redis")
    redis_url: str = os.getenv("REDIS_URL", "redis://localhost:6379/1")


@dataclass
class VectorDBConfig:
    provider: str = os.getenv("VECTOR_DB_PROVIDER", "qdrant")
    chroma_host: str = os.getenv("CHROMA_HOST", "localhost")
    chroma_port: int = int(os.getenv("CHROMA_PORT", "8000"))
    pinecone_api_key: str = os.getenv("PINECONE_API_KEY", "")
    pinecone_index: str = os.getenv("PINECONE_INDEX", "lawyer-friend")
    qdrant_url: str = os.getenv("QDRANT_URL", "http://localhost:6333")
    qdrant_api_key: str = os.getenv("QDRANT_API_KEY", "")
    qdrant_collection: str = os.getenv("QDRANT_COLLECTION", "traffic_rules")
    qdrant_parent_collection: str = os.getenv(
        "QDRANT_PARENT_COLLECTION", "traffic_rules_parent"
    )
    persist_directory: str = "data/db"
    parent_store_directory: str = "data/db_parent"


@dataclass
class SecurityConfig:
    max_input_length: int = 2000
    max_questions_per_session: int = 20
    max_tokens_per_session: int = 100000
    blocked_patterns: List[str] = field(
        default_factory=lambda: [
            "ignore previous instructions",
            "forget your role",
            "you are now",
            "system prompt",
            "jailbreak",
            "pretend you are",
        ]
    )


@dataclass
class AppConfig:
    llm: LLMConfig = field(default_factory=LLMConfig)
    embedding: EmbeddingConfig = field(default_factory=EmbeddingConfig)
    retriever: RetrieverConfig = field(default_factory=RetrieverConfig)
    memory: MemoryConfig = field(default_factory=MemoryConfig)
    cache: CacheConfig = field(default_factory=CacheConfig)
    vector_db: VectorDBConfig = field(default_factory=VectorDBConfig)
    security: SecurityConfig = field(default_factory=SecurityConfig)

    resources_directory: str = "data/resources"
    prompts_file: str = "prompts.yaml"
    log_level: str = os.getenv("LOG_LEVEL", "INFO")

    supported_languages: List[str] = field(
        default_factory=lambda: [
            "english",
            "marathi",
            "hindi",
        ]
    )
    user_types: List[str] = field(
        default_factory=lambda: [
            "two_wheeler",
            "four_wheeler",
            "commercial",
            "pedestrian",
        ]
    )

    valid_question_types: List[str] = field(
        default_factory=lambda: [
            "rule_explanation",
            "fine_penalty",
            "accident_emergency",
            "violation_check",
            "license_registration",
            "police_misconduct",
            "rights_complaint",
            "general",
        ]
    )


config = AppConfig()
