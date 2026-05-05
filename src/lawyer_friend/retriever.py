from typing import List, Dict, Optional, Tuple
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings
from .config import config
from .utils import logger, Timer

_embeddings = None
_vectorstore = None
_parent_vectorstore = None
_bm25_index = None
_bm25_corpus: List[Document] = []
_qdrant_client = None


def _get_embeddings():
    global _embeddings
    if _embeddings is None:
        _embeddings = HuggingFaceEmbeddings(
            model_name=config.embedding.model_name,
            encode_kwargs=config.embedding.encode_kwargs,
        )
    return _embeddings


def _get_qdrant_client():
    global _qdrant_client
    if _qdrant_client is None:
        from qdrant_client import QdrantClient

        qdrant_config = config.vector_db
        client_kwargs = {"url": qdrant_config.qdrant_url}
        if qdrant_config.qdrant_api_key:
            client_kwargs["api_key"] = qdrant_config.qdrant_api_key
        _qdrant_client = QdrantClient(**client_kwargs)
    return _qdrant_client


def _get_vectorstore():
    global _vectorstore
    if _vectorstore is None:
        from langchain_chroma import Chroma

        _vectorstore = Chroma(
            persist_directory=config.vector_db.persist_directory,
            embedding_function=_get_embeddings(),
        )
    return _vectorstore


def _get_parent_vectorstore() -> Optional[object]:
    global _parent_vectorstore
    if not config.retriever.enable_parent_child:
        return None

    if config.vector_db.provider == "qdrant":
        return "qdrant"

    if _parent_vectorstore is None:
        try:
            from langchain_chroma import Chroma

            _parent_vectorstore = Chroma(
                persist_directory=config.vector_db.parent_store_directory,
                embedding_function=_get_embeddings(),
            )
        except Exception as e:
            logger.warning(f"Parent vectorstore not available: {e}")
            return None
    return _parent_vectorstore


def _get_bm25_index():
    global _bm25_index, _bm25_corpus
    if _bm25_index is None:
        _build_bm25_from_db()
    return _bm25_index, _bm25_corpus


def _build_bm25_from_db():
    global _bm25_index, _bm25_corpus
    try:
        from rank_bm25 import BM25Okapi
        import re

        if config.vector_db.provider == "qdrant":
            client = _get_qdrant_client()
            collection_name = config.vector_db.qdrant_collection
            results = client.scroll(
                collection_name=collection_name,
                limit=10000,
                with_payload=True,
                with_vectors=False,
            )
            records = results[0]
            _bm25_corpus = []
            for record in records:
                payload = record.payload or {}
                page_content = payload.pop("page_content", "")
                if page_content:
                    _bm25_corpus.append(
                        Document(page_content=page_content, metadata=payload)
                    )
        else:
            vectorstore = _get_vectorstore()
            collection = vectorstore._collection
            result = collection.get(include=["documents", "metadatas"])

            doc_list = result.get("documents") or []
            meta_list = result.get("metadatas") or []

            if not doc_list:
                _bm25_index = None
                _bm25_corpus = []
                return

            _bm25_corpus = []
            for i, doc_text in enumerate(doc_list):
                metadata = meta_list[i] if i < len(meta_list) else {}
                _bm25_corpus.append(Document(page_content=doc_text, metadata=metadata))

        if not _bm25_corpus:
            _bm25_index = None
            _bm25_corpus = []
            return

        tokenized_corpus = []
        for doc in _bm25_corpus:
            tokens = re.findall(r"\b\w+\b", doc.page_content.lower())
            tokenized_corpus.append(tokens)

        _bm25_index = BM25Okapi(tokenized_corpus)
        logger.info(f"BM25 index built with {len(_bm25_corpus)} documents")
    except ImportError:
        logger.warning("rank_bm25 not installed, falling back to no BM25")
        _bm25_index = None
        _bm25_corpus = []
    except Exception as e:
        logger.error(f"Failed to build BM25 index: {e}")
        _bm25_index = None
        _bm25_corpus = []


def _bm25_search(query: str, top_k: int) -> List[Document]:
    import re

    bm25_index, corpus = _get_bm25_index()
    if bm25_index is None or not corpus:
        return []

    query_tokens = re.findall(r"\b\w+\b", query.lower())
    if not query_tokens:
        return []

    scores = bm25_index.get_scores(query_tokens)

    scored = []
    for idx, score in enumerate(scores):
        if score > 0:
            corpus[idx].metadata["bm25_score"] = round(float(score), 4)
            scored.append((corpus[idx], score))

    scored.sort(key=lambda x: x[1], reverse=True)
    return [doc for doc, _ in scored[:top_k]]


def _metadata_filter_query(question_type: str) -> Optional[dict]:
    if not config.retriever.enable_metadata_filter or not question_type:
        return None

    type_to_tag = {
        "fine_penalty": "fine_penalty",
        "accident_emergency": "accident_emergency",
        "license_registration": "license_registration",
        "police_misconduct": "police_misconduct",
        "rights_complaint": "rights_complaint",
    }

    tag = type_to_tag.get(question_type)
    if tag:
        return {"tags": {"$contains": tag}}
    return None


def _qdrant_search(
    query: str,
    question_type: str,
    top_k: int,
) -> List[Document]:
    from qdrant_client.models import Filter, FieldCondition, MatchValue

    client = _get_qdrant_client()
    embeddings = _get_embeddings()
    collection_name = config.vector_db.qdrant_collection

    query_filter = None
    if question_type:
        type_to_tag = {
            "fine_penalty": "fine_penalty",
            "accident_emergency": "accident_emergency",
            "license_registration": "license_registration",
            "police_misconduct": "police_misconduct",
            "rights_complaint": "rights_complaint",
        }
        tag = type_to_tag.get(question_type)
        if tag:
            query_filter = Filter(
                must=[FieldCondition(key="tags", match=MatchValue(value=tag))]
            )

    query_vector = embeddings.embed_query(query)

    results = client.query_points(
        collection_name=collection_name,
        query=query_vector,
        query_filter=query_filter,
        limit=top_k,
        with_payload=True,
    )

    documents = []
    for point in results.points:
        payload = dict(point.payload or {})
        page_content = payload.pop("page_content", "")
        if not page_content:
            continue
        payload["vector_distance"] = round(float(point.score or 0), 4)
        documents.append(Document(page_content=page_content, metadata=payload))

    logger.info(
        f"Qdrant vector search: {len(documents)} results",
        extra={"filter": str(query_filter)},
    )
    return documents


def _search_with_metadata_filter(
    query: str,
    question_type: str,
    top_k: int,
) -> List[Document]:
    if config.vector_db.provider == "qdrant":
        return _qdrant_search(query, question_type, top_k)

    vectorstore = _get_vectorstore()
    where_filter = _metadata_filter_query(question_type)

    if where_filter:
        try:
            query_embedding = _get_embeddings().embed_query(query)
            collection = vectorstore._collection
            results = collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k,
                where=where_filter,
                include=["documents", "metadatas", "distances"],
            )

            documents = []
            doc_list = results.get("documents") or [[]]
            meta_list = results.get("metadatas") or [[]]
            dist_list = results.get("distances") or [[]]

            first_docs = doc_list[0] if doc_list else []
            first_metas = meta_list[0] if meta_list else []
            first_dists = dist_list[0] if dist_list else []

            for i, doc_text in enumerate(first_docs):
                metadata = first_metas[i] if i < len(first_metas) else {}
                distance = first_dists[i] if i < len(first_dists) else 0
                metadata = dict(metadata)
                metadata["vector_distance"] = round(float(distance), 4)
                documents.append(Document(page_content=doc_text, metadata=metadata))

            logger.info(
                f"Metadata-filtered vector search: {len(documents)} results",
                extra={"filter": str(where_filter)},
            )
            return documents
        except Exception as e:
            logger.warning(f"Metadata filter failed, falling back: {e}")

    retriever = vectorstore.as_retriever(search_kwargs={"k": top_k})
    return retriever.invoke(query)


def _expand_to_parent_documents(child_docs: List[Document]) -> List[Document]:
    parent_store = _get_parent_vectorstore()
    if parent_store is None:
        return child_docs

    if config.vector_db.provider == "qdrant":
        return _expand_to_parent_qdrant(child_docs)

    parent_ids_seen = set()
    parent_docs = []

    for child in child_docs:
        parent_id = child.metadata.get("parent_id", "")
        if not parent_id or parent_id in parent_ids_seen:
            continue

        try:
            collection = parent_store._collection
            results = collection.get(
                where={"chunk_type": "parent"},
                include=["documents", "metadatas"],
            )

            doc_list = results.get("documents") or []
            meta_list = results.get("metadatas") or []

            for i, doc_text in enumerate(doc_list):
                metadata = meta_list[i] if i < len(meta_list) else {}
                expected_id = f"parent_{len(parent_docs)}"
                if expected_id == parent_id:
                    metadata = dict(metadata)
                    metadata["expanded_from_child"] = True
                    metadata["child_parent_id"] = parent_id
                    parent_doc = Document(page_content=doc_text, metadata=metadata)
                    parent_docs.append(parent_doc)
                    parent_ids_seen.add(parent_id)
                    break
        except Exception as e:
            logger.warning(f"Parent expansion failed for {parent_id}: {e}")

    if parent_docs:
        logger.info(
            f"Expanded {len(child_docs)} children to {len(parent_docs)} parents"
        )
        return parent_docs

    return child_docs


def _expand_to_parent_qdrant(child_docs: List[Document]) -> List[Document]:
    from qdrant_client.models import Filter, FieldCondition, MatchValue

    client = _get_qdrant_client()
    embeddings = _get_embeddings()
    parent_collection = config.vector_db.qdrant_parent_collection

    parent_ids_seen = set()
    parent_docs = []

    for child in child_docs:
        parent_id = child.metadata.get("parent_id", "")
        if not parent_id or parent_id in parent_ids_seen:
            continue

        try:
            query_vector = embeddings.embed_query(child.page_content[:200])

            results = client.query_points(
                collection_name=parent_collection,
                query=query_vector,
                query_filter=Filter(
                    must=[
                        FieldCondition(
                            key="chunk_type", match=MatchValue(value="parent")
                        )
                    ]
                ),
                limit=1,
                with_payload=True,
            )

            for point in results.points:
                payload = dict(point.payload or {})
                page_content = payload.pop("page_content", "")
                if not page_content:
                    continue
                payload["expanded_from_child"] = True
                payload["child_parent_id"] = parent_id
                payload["vector_distance"] = round(float(point.score or 0), 4)
                parent_doc = Document(page_content=page_content, metadata=payload)
                parent_docs.append(parent_doc)
                parent_ids_seen.add(parent_id)
                break
        except Exception as e:
            logger.warning(f"Qdrant parent expansion failed for {parent_id}: {e}")

    if parent_docs:
        logger.info(
            f"Expanded {len(child_docs)} children to {len(parent_docs)} parents (Qdrant)"
        )
        return parent_docs

    return child_docs


def _deduplicate_documents(documents: List[Document]) -> List[Document]:
    seen_content = set()
    unique = []
    for doc in documents:
        content_hash = hash(doc.page_content.strip()[:200])
        if content_hash not in seen_content:
            seen_content.add(content_hash)
            unique.append(doc)
    return unique


def _rerank_documents(
    query: str,
    documents: List[Document],
    top_k: Optional[int] = None,
) -> List[Document]:
    if not documents:
        return documents

    try:
        from sentence_transformers import CrossEncoder

        model = CrossEncoder(config.embedding.reranker_model)

        pairs = [(query, doc.page_content) for doc in documents]
        scores = model.predict(pairs)

        scored_docs = list(zip(documents, scores))
        scored_docs.sort(key=lambda x: x[1], reverse=True)

        if top_k:
            scored_docs = scored_docs[:top_k]

        reranked = []
        for doc, score in scored_docs:
            doc.metadata["rerank_score"] = round(float(score), 4)
            reranked.append(doc)

        logger.info(
            "Reranked documents",
            extra={"input_count": len(documents), "output_count": len(reranked)},
        )
        return reranked
    except Exception as e:
        logger.warning(f"Reranking failed, returning original order: {e}")
        return documents


def _reciprocal_rank_fusion(
    result_lists: List[Tuple[List[Document], float]],
    top_k: int = 10,
    k: int = 60,
) -> List[Document]:
    fused_scores: Dict[int, float] = {}
    doc_map: Dict[int, Document] = {}

    for results, weight in result_lists:
        for rank, doc in enumerate(results):
            doc_id = id(doc)
            rrf_score = weight / (k + rank + 1)
            fused_scores[doc_id] = fused_scores.get(doc_id, 0) + rrf_score
            if doc_id not in doc_map:
                doc_map[doc_id] = doc

    sorted_ids = sorted(fused_scores, key=lambda x: fused_scores[x], reverse=True)
    result = []
    for doc_id in sorted_ids[:top_k]:
        doc = doc_map[doc_id]
        doc.metadata["fusion_score"] = round(fused_scores[doc_id], 4)
        result.append(doc)

    return result


def _boost_by_type(documents: List[Document], question_type: str) -> List[Document]:
    boost_map = {
        "fine_penalty": ["fine_penalty", "fine_amounts"],
        "accident_emergency": ["accident_emergency"],
        "license_registration": ["license_registration"],
        "police_misconduct": ["police_misconduct"],
        "rights_complaint": ["rights_complaint"],
    }

    boost_tags = boost_map.get(question_type, [])
    if not boost_tags:
        return documents

    boosted = []
    for doc in documents:
        tags = doc.metadata.get("tags", [])
        if any(t in tags for t in boost_tags):
            doc.metadata["type_boost"] = True
            boosted.insert(0, doc)
        else:
            boosted.append(doc)

    return boosted


def hybrid_search(
    query: str,
    question_type: str = "",
    top_k: Optional[int] = None,
) -> List[Document]:
    if top_k is None:
        top_k = config.retriever.final_k

    with Timer("hybrid_search"):
        vector_results = _search_with_metadata_filter(
            query, question_type, config.retriever.vector_k
        )
        logger.info(
            "Vector search complete",
            extra={"query": query[:50], "result_count": len(vector_results)},
        )

        bm25_results = _bm25_search(query, config.retriever.bm25_k)
        logger.info(
            "BM25 search complete",
            extra={"result_count": len(bm25_results)},
        )

        fused = _reciprocal_rank_fusion(
            [
                (vector_results, 1.0),
                (bm25_results, 0.6),
            ],
            top_k=config.retriever.final_k * 2,
        )

        fused = _deduplicate_documents(fused)

        if question_type:
            fused = _boost_by_type(fused, question_type)

        if config.retriever.enable_parent_child:
            fused = _expand_to_parent_documents(fused)

        reranked = _rerank_documents(query, fused, top_k=top_k)

        return reranked[:top_k]
