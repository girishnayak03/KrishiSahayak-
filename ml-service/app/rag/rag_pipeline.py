"""
KrishiSahayak - RAG Pipeline
Retrieval-Augmented Generation for agricultural advisory using ChromaDB.
Supports code-mixed Hindi-Marathi-English queries.
"""

import logging
from typing import List, Optional

logger = logging.getLogger(__name__)

# Try to import ChromaDB and sentence-transformers
try:
    import chromadb
    from chromadb.config import Settings
    CHROMADB_AVAILABLE = True
except ImportError:
    CHROMADB_AVAILABLE = False
    logger.warning("ChromaDB not installed. RAG pipeline will use fallback.")

try:
    from sentence_transformers import SentenceTransformer
    SBERT_AVAILABLE = True
except ImportError:
    SBERT_AVAILABLE = False
    logger.warning("sentence-transformers not installed. RAG will use basic search.")


class RAGPipeline:
    """Retrieval-Augmented Generation pipeline for agricultural queries."""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self._setup()

    def _setup(self):
        """Initialize the vector store and embeddings."""
        self.is_ready = False

        if not CHROMADB_AVAILABLE:
            logger.warning("RAG pipeline: ChromaDB not available, using keyword fallback")
            self._load_documents_fallback()
            return

        try:
            # Use in-memory ChromaDB for simplicity
            self.client = chromadb.Client(Settings(anonymized_telemetry=False))

            # Create or get collection
            self.collection = self.client.get_or_create_collection(
                name="krishisahayak_knowledge",
                metadata={"hnsw:space": "cosine"}
            )

            # Load documents if collection is empty
            if self.collection.count() == 0:
                self._index_documents()

            self.is_ready = True
            logger.info(f"RAG pipeline ready with {self.collection.count()} documents")

        except Exception as e:
            logger.error(f"RAG setup failed: {e}")
            self._load_documents_fallback()

    def _load_documents_fallback(self):
        """Fallback: load documents for keyword matching."""
        from app.rag.knowledge_base import AGRICULTURAL_DOCUMENTS
        self.documents = AGRICULTURAL_DOCUMENTS
        self.is_ready = True
        logger.info(f"RAG fallback: {len(self.documents)} documents loaded for keyword search")

    def _index_documents(self):
        """Index all agricultural documents into ChromaDB."""
        from app.rag.knowledge_base import AGRICULTURAL_DOCUMENTS

        ids = []
        documents = []
        metadatas = []

        for doc in AGRICULTURAL_DOCUMENTS:
            ids.append(doc["id"])
            documents.append(f"{doc['title']}\n{doc['content']}")
            metadatas.append({
                "category": doc["category"],
                "language": doc["language"],
                "title": doc["title"],
            })

        self.collection.add(
            ids=ids,
            documents=documents,
            metadatas=metadatas,
        )
        logger.info(f"Indexed {len(ids)} documents into ChromaDB")

    def retrieve(self, query: str, language: Optional[str] = None, top_k: int = 3) -> List[dict]:
        """Retrieve relevant documents for a query."""
        if not self.is_ready:
            return []

        # ChromaDB-based retrieval
        if CHROMADB_AVAILABLE and hasattr(self, 'collection'):
            try:
                where_filter = None
                if language and language != "en":
                    # Include both English and the user's language
                    where_filter = {"$or": [
                        {"language": language},
                        {"language": "en"}
                    ]}

                results = self.collection.query(
                    query_texts=[query],
                    n_results=top_k,
                    where=where_filter,
                )

                retrieved = []
                if results and results["documents"]:
                    for i, doc in enumerate(results["documents"][0]):
                        metadata = results["metadatas"][0][i] if results["metadatas"] else {}
                        distance = results["distances"][0][i] if results["distances"] else 1.0
                        retrieved.append({
                            "content": doc,
                            "title": metadata.get("title", ""),
                            "category": metadata.get("category", ""),
                            "relevance": round(1 - distance, 3),
                        })
                return retrieved

            except Exception as e:
                logger.error(f"ChromaDB query failed: {e}")

        # Fallback: keyword matching
        return self._keyword_search(query, language, top_k)

    def _keyword_search(self, query: str, language: Optional[str], top_k: int) -> List[dict]:
        """Simple keyword-based search as fallback."""
        query_lower = query.lower()
        scored = []

        for doc in self.documents:
            content = (doc["title"] + " " + doc["content"]).lower()
            # Count keyword matches
            score = sum(1 for word in query_lower.split() if word in content and len(word) > 2)

            # Boost for matching language
            if language and doc["language"] == language:
                score += 2

            if score > 0:
                scored.append((score, doc))

        scored.sort(key=lambda x: x[0], reverse=True)

        return [
            {
                "content": f"{doc['title']}\n{doc['content']}",
                "title": doc["title"],
                "category": doc["category"],
                "relevance": min(score / 10, 1.0),
            }
            for score, doc in scored[:top_k]
        ]

    def build_context(self, query: str, language: Optional[str] = None) -> str:
        """Retrieve documents and format them as context for the LLM."""
        docs = self.retrieve(query, language, top_k=3)

        if not docs:
            return ""

        context_parts = ["RETRIEVED AGRICULTURAL KNOWLEDGE (use this to ground your response):"]
        for i, doc in enumerate(docs, 1):
            context_parts.append(f"\n--- Source {i}: {doc['title']} (relevance: {doc['relevance']}) ---")
            context_parts.append(doc["content"])

        context_parts.append("\n--- End of retrieved knowledge ---")
        context_parts.append("Use the above information to provide accurate, grounded responses. Cite specific numbers and schemes when available.")

        return "\n".join(context_parts)
