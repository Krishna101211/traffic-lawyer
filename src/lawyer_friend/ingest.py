import os
import re
from typing import List, Dict, Tuple, Optional
from dotenv import load_dotenv
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_core.documents import Document
from .config import config
from .utils import logger, Timer

load_dotenv()

SECTION_SPLIT_PATTERN = re.compile(
    r"(?=(?:^|\n)\s*(?:Section|Sec\.?)\s*\d+(?:\s*[A-Z])?\.)",
    re.IGNORECASE | re.MULTILINE,
)
RULE_SPLIT_PATTERN = re.compile(
    r"(?=(?:^|\n)\s*(?:Rule|R\.?)\s*\d+(?:\s*[A-Z])?\.)",
    re.IGNORECASE | re.MULTILINE,
)
SECTION_PATTERN = re.compile(
    r"(?:Section|Sec\.?)\s*(\d+(?:\s*[A-Z])?)",
    re.IGNORECASE,
)
RULE_PATTERN = re.compile(
    r"(?:Rule|R\.?)\s*(\d+(?:\s*[A-Z])?)",
    re.IGNORECASE,
)
CHAPTER_PATTERN = re.compile(
    r"(?:Chapter|Ch\.?)\s*(\d+(?:\s*[A-Z])?)",
    re.IGNORECASE,
)
OFFENCE_PATTERN = re.compile(
    r"(?:offence|offense|violation)\s*(?:no\.?|number|#)?\s*(\d+)",
    re.IGNORECASE,
)
FINE_PATTERN = re.compile(
    r"(?:Rs\.?|INR|rupees?)\s*([\d,]+)",
    re.IGNORECASE,
)
TABLE_PATTERN = re.compile(
    r"(?:^|\n)([^\n]*(?:offence|fine|penalty|amount|fee|sl\.?|serial)[^\n]*\n"
    r"(?:[-–—|]{2,}[^\n]*\n)?)",
    re.IGNORECASE,
)


def _extract_metadata(text: str, source_file: str, page: int) -> dict:
    metadata = {
        "source": source_file,
        "page": page,
        "source_file": source_file,
    }

    section_match = SECTION_PATTERN.search(text)
    if section_match:
        metadata["section"] = section_match.group(1).strip()

    rule_match = RULE_PATTERN.search(text)
    if rule_match:
        metadata["rule"] = rule_match.group(1).strip()

    chapter_match = CHAPTER_PATTERN.search(text)
    if chapter_match:
        metadata["chapter"] = chapter_match.group(1).strip()

    offence_match = OFFENCE_PATTERN.search(text)
    if offence_match:
        metadata["offence_number"] = offence_match.group(1).strip()

    fine_matches = FINE_PATTERN.findall(text)
    if fine_matches:
        metadata["fine_amounts"] = [f.replace(",", "") for f in fine_matches]

    text_lower = text.lower()
    category_keywords = {
        "fine_penalty": [
            "fine",
            "penalty",
            "compounding",
            "challan",
            "amount",
            "rupees",
        ],
        "accident_emergency": [
            "accident",
            "collision",
            "crash",
            "fir",
            "injury",
            "fatal",
        ],
        "license_registration": [
            "license",
            "licence",
            "registration",
            "permit",
            "rc",
            "dl",
        ],
        "police_misconduct": [
            "police",
            "officer",
            "harassment",
            "bribe",
            "seize",
            "confiscate",
        ],
        "rights_complaint": ["rights", "complaint", "grievance", "appeal", "challenge"],
    }
    tags = []
    for cat, keywords in category_keywords.items():
        if any(kw in text_lower for kw in keywords):
            tags.append(cat)
    if tags:
        metadata["tags"] = tags

    has_table = bool(TABLE_PATTERN.search(text))
    if has_table:
        metadata["contains_table"] = True

    return metadata


def _enrich_documents(documents: List[Document], source_file: str) -> List[Document]:
    enriched = []
    for doc in documents:
        page = doc.metadata.get("page", 0)
        extra_meta = _extract_metadata(doc.page_content, source_file, page)
        doc.metadata.update(extra_meta)
        enriched.append(doc)
    return enriched


def _split_by_structure(text: str) -> List[str]:
    section_splits = SECTION_SPLIT_PATTERN.split(text)
    if len(section_splits) > 1:
        return [s.strip() for s in section_splits if s.strip()]

    rule_splits = RULE_SPLIT_PATTERN.split(text)
    if len(rule_splits) > 1:
        return [s.strip() for s in rule_splits if s.strip()]

    return [text]


def _create_parent_child_chunks(
    documents: List[Document],
) -> Tuple[List[Document], List[Document], Dict[str, Document]]:
    parent_splitter = RecursiveCharacterTextSplitter(
        chunk_size=config.retriever.parent_chunk_size,
        chunk_overlap=config.retriever.parent_chunk_overlap,
        add_start_index=True,
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    child_splitter = RecursiveCharacterTextSplitter(
        chunk_size=config.retriever.child_chunk_size,
        chunk_overlap=config.retriever.child_chunk_overlap,
        add_start_index=True,
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    parent_docs: List[Document] = []
    child_docs: List[Document] = []
    parent_map: Dict[str, Document] = {}

    for doc in documents:
        structure_splits = _split_by_structure(doc.page_content)

        if len(structure_splits) > 1 and len(structure_splits[0]) > 100:
            for split_text in structure_splits:
                parent = Document(
                    page_content=split_text,
                    metadata={
                        **doc.metadata,
                        "chunk_type": "parent",
                    },
                )
                parent_idx = len(parent_docs)
                parent_docs.append(parent)
                parent_id = f"parent_{parent_idx}"

                children = child_splitter.split_documents([parent])
                for child in children:
                    child.metadata["parent_id"] = parent_id
                    child.metadata["chunk_type"] = "child"
                    child_docs.append(child)

                parent_map[parent_id] = parent
        else:
            parents = parent_splitter.split_documents([doc])
            for parent in parents:
                parent.metadata["chunk_type"] = "parent"
                parent_idx = len(parent_docs)
                parent_docs.append(parent)
                parent_id = f"parent_{parent_idx}"

                children = child_splitter.split_documents([parent])
                for child in children:
                    child.metadata["parent_id"] = parent_id
                    child.metadata["chunk_type"] = "child"
                    child_docs.append(child)

                parent_map[parent_id] = parent

    logger.info(
        f"Parent-child chunking: {len(parent_docs)} parents, {len(child_docs)} children"
    )
    return parent_docs, child_docs, parent_map


def _get_qdrant_client():
    from qdrant_client import QdrantClient
    from qdrant_client.models import Distance, VectorParams

    qdrant_config = config.vector_db
    client_kwargs = {"url": qdrant_config.qdrant_url}
    if qdrant_config.qdrant_api_key:
        client_kwargs["api_key"] = qdrant_config.qdrant_api_key

    client = QdrantClient(**client_kwargs)
    return client


def _get_embeddings():
    return HuggingFaceEmbeddings(
        model_name=config.embedding.model_name,
        encode_kwargs=config.embedding.encode_kwargs,
    )


def _ingest_qdrant(
    parent_docs: List[Document],
    child_docs: List[Document],
) -> Tuple[int, int]:
    from qdrant_client import QdrantClient
    from qdrant_client.models import Distance, VectorParams, PointStruct
    import uuid

    client = _get_qdrant_client()
    embeddings = _get_embeddings()
    qdrant_config = config.vector_db

    child_collection = qdrant_config.qdrant_collection
    parent_collection = qdrant_config.qdrant_parent_collection

    sample_embedding = embeddings.embed_query("test")
    vector_size = len(sample_embedding)

    existing_collections = [c.name for c in client.get_collections().collections]

    if child_collection not in existing_collections:
        client.create_collection(
            collection_name=child_collection,
            vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE),
        )
        logger.info(f"Created Qdrant collection: {child_collection}")

    if parent_collection not in existing_collections:
        client.create_collection(
            collection_name=parent_collection,
            vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE),
        )
        logger.info(f"Created Qdrant collection: {parent_collection}")

    batch_size = 50

    for i in range(0, len(child_docs), batch_size):
        batch = child_docs[i : i + batch_size]
        batch_num = i // batch_size + 1
        total_batches = (len(child_docs) + batch_size - 1) // batch_size

        texts = [doc.page_content for doc in batch]
        vectors = embeddings.embed_documents(texts)

        points = []
        for j, (doc, vec) in enumerate(zip(batch, vectors)):
            metadata = dict(doc.metadata)
            metadata["page_content"] = doc.page_content
            points.append(
                PointStruct(
                    id=str(uuid.uuid4()),
                    vector=vec,
                    payload=metadata,
                )
            )

        client.upsert(collection_name=child_collection, points=points)
        logger.info(
            f"Child batch {batch_num}/{total_batches} ({len(batch)} chunks) ingested to Qdrant"
        )

    for i in range(0, len(parent_docs), batch_size):
        batch = parent_docs[i : i + batch_size]
        batch_num = i // batch_size + 1
        total_batches = (len(parent_docs) + batch_size - 1) // batch_size

        texts = [doc.page_content for doc in batch]
        vectors = embeddings.embed_documents(texts)

        points = []
        for j, (doc, vec) in enumerate(zip(batch, vectors)):
            metadata = dict(doc.metadata)
            metadata["page_content"] = doc.page_content
            points.append(
                PointStruct(
                    id=str(uuid.uuid4()),
                    vector=vec,
                    payload=metadata,
                )
            )

        client.upsert(collection_name=parent_collection, points=points)
        logger.info(
            f"Parent batch {batch_num}/{total_batches} ({len(batch)} chunks) ingested to Qdrant"
        )

    logger.info(
        f"Qdrant ingestion complete. Child: '{child_collection}', Parent: '{parent_collection}'"
    )
    return len(child_docs), len(parent_docs)


def _ingest_chroma(
    parent_docs: List[Document],
    child_docs: List[Document],
) -> Tuple[int, int]:
    from langchain_chroma import Chroma

    persist_directory = config.vector_db.persist_directory
    parent_persist = config.vector_db.parent_store_directory
    embeddings = _get_embeddings()

    child_vectorstore = Chroma(
        embedding_function=embeddings,
        persist_directory=persist_directory,
    )

    batch_size = 50
    for i in range(0, len(child_docs), batch_size):
        batch = child_docs[i : i + batch_size]
        batch_num = i // batch_size + 1
        total_batches = (len(child_docs) + batch_size - 1) // batch_size
        logger.info(f"Child batch {batch_num}/{total_batches} ({len(batch)} chunks)")
        child_vectorstore.add_documents(batch)

    parent_vectorstore = Chroma(
        embedding_function=embeddings,
        persist_directory=parent_persist,
    )

    for i in range(0, len(parent_docs), batch_size):
        batch = parent_docs[i : i + batch_size]
        batch_num = i // batch_size + 1
        total_batches = (len(parent_docs) + batch_size - 1) // batch_size
        logger.info(f"Parent batch {batch_num}/{total_batches} ({len(batch)} chunks)")
        parent_vectorstore.add_documents(batch)

    logger.info(
        f"Chroma ingestion complete. Child DB: '{persist_directory}', Parent DB: '{parent_persist}'"
    )
    return len(child_docs), len(parent_docs)


def is_qdrant_ready() -> bool:
    if config.vector_db.provider != "qdrant":
        return False
    try:
        client = _get_qdrant_client()
        collections = [c.name for c in client.get_collections().collections]
        return config.vector_db.qdrant_collection in collections
    except Exception as e:
        logger.warning(f"Qdrant not available: {e}")
        return False


def is_data_ingested() -> bool:
    if config.vector_db.provider == "qdrant":
        return is_qdrant_ready()
    else:
        persist_dir = config.vector_db.persist_directory
        return os.path.exists(persist_dir) and os.listdir(persist_dir)
    return False


def ingest_data():
    resource_path = config.resources_directory

    logger.info("Starting ingestion pipeline")
    embeddings = _get_embeddings()

    documents = []
    for file in sorted(os.listdir(resource_path)):
        if file.endswith(".pdf"):
            logger.info(f"Loading PDF: {file}")
            loader = PyPDFLoader(os.path.join(resource_path, file))
            try:
                docs = loader.load()
                docs = _enrich_documents(docs, file)
                documents.extend(docs)
                logger.info(f"Loaded {len(docs)} pages from {file}")
            except Exception as e:
                logger.error(f"Error loading {file}: {e}")

    logger.info(f"Total pages loaded: {len(documents)}")

    if config.retriever.enable_parent_child:
        parent_docs, child_docs, parent_map = _create_parent_child_chunks(documents)

        if config.vector_db.provider == "qdrant":
            return _ingest_qdrant(parent_docs, child_docs)
        else:
            return _ingest_chroma(parent_docs, child_docs)
    else:
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=config.retriever.parent_chunk_size,
            chunk_overlap=config.retriever.parent_chunk_overlap,
            add_start_index=True,
            separators=["\n\n", "\n", ". ", " ", ""],
        )
        all_splits = text_splitter.split_documents(documents)
        logger.info(f"Total chunks created: {len(all_splits)}")

        if config.vector_db.provider == "qdrant":
            return _ingest_qdrant(all_splits, [])
        else:
            from langchain_chroma import Chroma

            persist_directory = config.vector_db.persist_directory
            vectorstore = Chroma(
                embedding_function=embeddings,
                persist_directory=persist_directory,
            )

            batch_size = 50
            for i in range(0, len(all_splits), batch_size):
                batch = all_splits[i : i + batch_size]
                batch_num = i // batch_size + 1
                total_batches = (len(all_splits) + batch_size - 1) // batch_size
                logger.info(
                    f"Ingesting batch {batch_num}/{total_batches} ({len(batch)} chunks)"
                )
                vectorstore.add_documents(batch)

            logger.info(f"Ingestion complete. Database saved to '{persist_directory}'")
            return len(all_splits), 0


if __name__ == "__main__":
    with Timer("full_ingestion"):
        result = ingest_data()
    if isinstance(result, tuple):
        print(f"Ingested {result[0]} child chunks, {result[1]} parent chunks")
    else:
        print(f"Ingested {result} chunks")
