import logging
from pathlib import Path
from uuid import uuid5, NAMESPACE_URL

import numpy as np
from qdrant_client import QdrantClient, models

from app.config import Settings
from app.schemas import ChunkMetadata

logger = logging.getLogger("dqas-ai")


class VectorStore:
    def __init__(self, settings_or_index_dir: Settings | Path, dimension: int):
        # Keep the constructor tolerant so older startup code fails softly during upgrades.
        if not isinstance(settings_or_index_dir, Settings):
            from app.config import get_settings

            settings = get_settings()
        else:
            settings = settings_or_index_dir

        self.settings = settings
        self.dimension = dimension
        self.collection_name = settings.qdrant_collection
        self.client = QdrantClient(
            url=settings.qdrant_url,
            api_key=settings.qdrant_api_key,
            timeout=30,
        )
        self._ensure_collection()

    def add_document(self, embeddings: np.ndarray, metadatas: list[ChunkMetadata], replace_existing: bool = True) -> None:
        if len(metadatas) == 0:
            logger.warning("QDRANT_ADD skipped empty metadata")
            return
        if embeddings.ndim != 2 or embeddings.shape[1] != self.dimension:
            raise ValueError(f"Embedding dimension mismatch: expected {self.dimension}, got {embeddings.shape}")
        if embeddings.shape[0] != len(metadatas):
            raise ValueError(f"Embedding count mismatch: vectors={embeddings.shape[0]} metadata={len(metadatas)}")

        user_id = str(metadatas[0].userId)
        document_id = int(metadatas[0].documentId)
        if replace_existing:
            self.delete_document(user_id, document_id)

        points = [
            models.PointStruct(
                id=self._point_id(metadata),
                vector=embeddings[index].astype("float32").tolist(),
                payload=self._payload(metadata),
            )
            for index, metadata in enumerate(metadatas)
        ]
        self.client.upsert(collection_name=self.collection_name, points=points, wait=True)
        logger.info(
            "QDRANT_ADD collection=%s documentId=%s userId=%s added=%s total=%s",
            self.collection_name,
            document_id,
            user_id,
            len(points),
            self.total_vectors,
        )

    def search(
        self,
        query_embedding: np.ndarray,
        user_id: str,
        document_ids: list[int],
        top_k: int,
        score_threshold: float | None = None,
    ) -> list[tuple[ChunkMetadata, float]]:
        query_filter = self._build_filter(str(user_id), document_ids)
        query_vector = np.asarray(query_embedding, dtype="float32").reshape(-1).tolist()
        points = self._query_points(query_vector, query_filter, top_k, score_threshold)

        results: list[tuple[ChunkMetadata, float]] = []
        for point in points:
            payload = point.payload or {}
            metadata = ChunkMetadata.model_validate(payload)
            results.append((metadata, float(point.score)))

        logger.info(
            "QDRANT_SEARCH collection=%s userId=%s documentIds=%s requested=%s found=%s",
            self.collection_name,
            user_id,
            document_ids,
            top_k,
            len(results),
        )
        return results

    def get_context_neighbors(
        self,
        user_id: str,
        document_id: int,
        chunk_index: int,
        page_number: int | None,
        window: int,
        same_page: bool,
        limit: int,
    ) -> list[ChunkMetadata]:
        if window <= 0 and not same_page:
            return []

        neighbors: list[ChunkMetadata] = []
        seen: set[int] = {chunk_index}

        filters: list[models.Filter] = []
        if window > 0:
            indices = [index for index in range(chunk_index - window, chunk_index + window + 1) if index >= 0]
            filters.append(self._context_index_filter(user_id, document_id, indices))
        if same_page and page_number is not None:
            filters.append(self._context_page_filter(user_id, document_id, page_number))

        for query_filter in filters:
            points, _offset = self.client.scroll(
                collection_name=self.collection_name,
                scroll_filter=query_filter,
                limit=max(limit + 1, 8),
                with_payload=True,
                with_vectors=False,
            )
            for point in points:
                metadata = ChunkMetadata.model_validate(point.payload or {})
                if metadata.chunkIndex in seen:
                    continue
                seen.add(metadata.chunkIndex)
                neighbors.append(metadata)

        neighbors.sort(key=lambda item: (abs(item.chunkIndex - chunk_index), item.chunkIndex))
        return neighbors[:limit]

    def delete_document(self, user_id: str, document_id: int, persist: bool = True) -> int:
        before = self._count(self._document_filter(user_id, document_id))
        if before == 0:
            return 0
        self.client.delete(
            collection_name=self.collection_name,
            points_selector=models.FilterSelector(filter=self._document_filter(user_id, document_id)),
            wait=True,
        )
        return before

    def delete_documents(self, user_id: str, document_ids: list[int]) -> int:
        deleted = 0
        for document_id in document_ids:
            deleted += self.delete_document(user_id, document_id)
        return deleted

    def debug_stats(self) -> dict:
        by_user: dict[str, int] = {}
        by_document: dict[str, int] = {}
        total = 0
        offset = None
        while True:
            points, offset = self.client.scroll(
                collection_name=self.collection_name,
                limit=1000,
                offset=offset,
                with_payload=True,
                with_vectors=False,
            )
            for point in points:
                payload = point.payload or {}
                user_id = str(payload.get("userId"))
                document_id = str(payload.get("documentId"))
                by_user[user_id] = by_user.get(user_id, 0) + 1
                by_document[document_id] = by_document.get(document_id, 0) + 1
                total += 1
            if offset is None:
                break
        return {
            "vectors": total,
            "byUser": by_user,
            "byDocument": by_document,
            "qdrantUrl": self.settings.qdrant_url,
            "collection": self.collection_name,
            "mode": "dense",
        }

    @property
    def total_vectors(self) -> int:
        return self._count()

    def _ensure_collection(self) -> None:
        if not self.client.collection_exists(self.collection_name):
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=models.VectorParams(size=self.dimension, distance=models.Distance.COSINE),
            )
            self._create_payload_indexes()
            logger.info("QDRANT_COLLECTION_CREATED collection=%s dimension=%s", self.collection_name, self.dimension)
            return

        collection = self.client.get_collection(self.collection_name)
        vectors = collection.config.params.vectors
        actual_size = None
        if isinstance(vectors, models.VectorParams):
            actual_size = vectors.size
        elif isinstance(vectors, dict) and "" in vectors:
            actual_size = vectors[""].size
        if actual_size is not None and actual_size != self.dimension:
            raise ValueError(
                f"Qdrant collection '{self.collection_name}' has dimension {actual_size}, "
                f"but embedding model '{self.settings.embedding_model}' produces {self.dimension}. "
                "Use a new QDRANT_COLLECTION or recreate the collection."
            )
        self._create_payload_indexes()

    def _create_payload_indexes(self) -> None:
        for field, schema in (
            ("userId", models.PayloadSchemaType.KEYWORD),
            ("documentId", models.PayloadSchemaType.INTEGER),
        ):
            try:
                self.client.create_payload_index(
                    collection_name=self.collection_name,
                    field_name=field,
                    field_schema=schema,
                    wait=True,
                )
            except Exception as exc:
                logger.debug("QDRANT_INDEX_SKIPPED field=%s error=%s", field, exc)

    def _query_points(
        self,
        query_vector: list[float],
        query_filter: models.Filter,
        top_k: int,
        score_threshold: float | None,
    ):
        if hasattr(self.client, "query_points"):
            response = self.client.query_points(
                collection_name=self.collection_name,
                query=query_vector,
                query_filter=query_filter,
                limit=top_k,
                with_payload=True,
                with_vectors=False,
                score_threshold=score_threshold,
            )
            return response.points
        return self.client.search(
            collection_name=self.collection_name,
            query_vector=query_vector,
            query_filter=query_filter,
            limit=top_k,
            with_payload=True,
            with_vectors=False,
            score_threshold=score_threshold,
        )

    def _count(self, query_filter: models.Filter | None = None) -> int:
        return int(
            self.client.count(
                collection_name=self.collection_name,
                count_filter=query_filter,
                exact=True,
            ).count
        )

    @staticmethod
    def _payload(metadata: ChunkMetadata) -> dict:
        payload = metadata.model_dump()
        payload["userId"] = str(payload.get("userId") or "default")
        payload["documentId"] = int(payload["documentId"])
        return payload

    @staticmethod
    def _point_id(metadata: ChunkMetadata) -> str:
        return str(uuid5(NAMESPACE_URL, f"dqas:{metadata.userId}:{metadata.documentId}:{metadata.chunkIndex}"))

    @staticmethod
    def _document_filter(user_id: str, document_id: int) -> models.Filter:
        return models.Filter(
            must=[
                models.FieldCondition(key="userId", match=models.MatchValue(value=str(user_id))),
                models.FieldCondition(key="documentId", match=models.MatchValue(value=int(document_id))),
            ]
        )

    @staticmethod
    def _context_index_filter(
        user_id: str,
        document_id: int,
        indices: list[int],
    ) -> models.Filter:
        return models.Filter(
            must=[
                models.FieldCondition(key="userId", match=models.MatchValue(value=str(user_id))),
                models.FieldCondition(key="documentId", match=models.MatchValue(value=int(document_id))),
                models.FieldCondition(key="chunkIndex", match=models.MatchAny(any=indices)),
            ],
        )

    @staticmethod
    def _context_page_filter(
        user_id: str,
        document_id: int,
        page_number: int,
    ) -> models.Filter:
        return models.Filter(
            must=[
                models.FieldCondition(key="userId", match=models.MatchValue(value=str(user_id))),
                models.FieldCondition(key="documentId", match=models.MatchValue(value=int(document_id))),
                models.FieldCondition(key="pageNumber", match=models.MatchValue(value=int(page_number))),
            ],
        )

    @staticmethod
    def _build_filter(user_id: str, document_ids: list[int]) -> models.Filter:
        must = []
        if document_ids:
            must.append(models.FieldCondition(key="documentId", match=models.MatchAny(any=[int(v) for v in document_ids])))
        return models.Filter(
            must=must,
            should=[
                models.FieldCondition(key="userId", match=models.MatchValue(value=str(user_id))),
                models.FieldCondition(key="userId", match=models.MatchValue(value="default")),
            ],
        )
