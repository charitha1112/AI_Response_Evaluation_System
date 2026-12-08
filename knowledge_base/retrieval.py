import chromadb
import re
import numpy as np
from pathlib import Path
from chromadb.utils.embedding_functions import DefaultEmbeddingFunction


# ==========================================
# CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).parent
DB_DIR = BASE_DIR / "chroma_db"

COLLECTIONS = [
    "ai_evaluation_knowledge",
    "technical_reference_knowledge"
]

TOP_K = 3
CANDIDATES_PER_COLLECTION = 10
MIN_SIMILARITY = 0.30

STOP_WORDS = {
    "what", "is", "are", "was", "were", "the", "a", "an",
    "in", "on", "of", "to", "for", "and", "or", "how",
    "why", "who", "which", "with", "explain", "describe"
}

ORDINALS = (
    "second", "third", "fourth", "fifth",
    "sixth", "seventh", "eighth", "ninth",
    "tenth"
)

COMPARISON_SYNONYMS = {
    "largest": {"largest", "biggest", "greatest"},
    "biggest": {"biggest", "largest", "greatest"},
    "smallest": {"smallest", "tiniest"},
    "fastest": {"fastest", "quickest"},
    "slowest": {"slowest"},
    "highest": {"highest", "greatest"},
    "lowest": {"lowest", "smallest"},
    "oldest": {"oldest", "earliest"},
    "youngest": {"youngest", "newest"},
    "longest": {"longest"},
    "shortest": {"shortest"},
    "strongest": {"strongest"},
    "weakest": {"weakest"},
    "heaviest": {"heaviest"},
    "lightest": {"lightest"}
}

# ==========================================
# TEXT PROCESSING
# ==========================================

def tokenize(text):

    words = re.findall(
        r"[a-z0-9]+",
        str(text).lower()
    )

    return {
        word for word in words
        if word not in STOP_WORDS and len(word) > 1
    }


# ==========================================
# COMPARISON FOCUS FILTER
# ==========================================

def matches_question_focus(question, document):

    question_words = tokenize(question)
    document_words = tokenize(document)

    comparison_terms = set(COMPARISON_SYNONYMS)

    required_comparison = (
        question_words & comparison_terms
    )

    if required_comparison:

        for term in required_comparison:

            accepted_terms = COMPARISON_SYNONYMS[term]

            if not (accepted_terms & document_words):
                return False

    return True


# ==========================================
# CONFLICTING RANK FILTER
# ==========================================

def has_superlative_conflict(question, document):

    question = question.lower()
    document = document.lower()

    if "largest" not in question:
        return False

    if "planet" not in question:
        return False

    for ordinal in ORDINALS:

        pattern = (
            rf"\b{ordinal}-largest\b"
            rf".{{0,60}}\bplanet\b"
        )

        if re.search(pattern, document):
            return True

    return False


# ==========================================
# RETRIEVAL FUNCTION
# ==========================================

def retrieve_context(question):

    print("\nConnecting to ChromaDB...")

    client = chromadb.PersistentClient(
        path=str(DB_DIR)
    )

    embedding_function = DefaultEmbeddingFunction()

    query_embedding = np.array(
        embedding_function([question])[0],
        dtype=float
    )

    query_words = tokenize(question)

    all_results = []
    seen_documents = set()

    # ======================================
    # SEARCH COLLECTIONS
    # ======================================

    for collection_name in COLLECTIONS:

        try:

            collection = client.get_collection(
                name=collection_name,
                embedding_function=embedding_function
            )

            count = collection.count()

            if count == 0:
                continue

            results = collection.query(
                query_texts=[question],
                n_results=min(
                    CANDIDATES_PER_COLLECTION,
                    count
                ),
                include=[
                    "documents",
                    "embeddings",
                    "metadatas"
                ]
            )

            documents = results.get(
                "documents", [[]]
            )[0]

            embeddings = results.get(
                "embeddings", [[]]
            )[0]

            metadatas = results.get(
                "metadatas", [[]]
            )[0]

            # ==================================
            # PROCESS DOCUMENTS
            # ==================================

            for doc, embedding, metadata in zip(
                documents,
                embeddings,
                metadatas
            ):

                if not doc or embedding is None:
                    continue

                # Remove duplicate documents.
                document_key = re.sub(
                    r"\s+",
                    " ",
                    doc.strip().lower()
                )

                if document_key in seen_documents:
                    continue

                seen_documents.add(document_key)

                # Reject explicit ranking conflicts.
                if has_superlative_conflict(
                    question,
                    doc
                ):

                    print(
                        "Rejected conflicting evidence:",
                        doc[:120]
                    )

                    continue

                # Check whether document addresses
                # the comparison in the question.
                if not matches_question_focus(
                    question,
                    doc
                ):

                    print(
                        "Rejected irrelevant comparison:",
                        doc[:120]
                    )

                    continue

                # ==================================
                # SEMANTIC SIMILARITY
                # ==================================

                doc_embedding = np.array(
                    embedding,
                    dtype=float
                )

                denominator = (
                    np.linalg.norm(query_embedding)
                    * np.linalg.norm(doc_embedding)
                )

                if denominator == 0:
                    continue

                semantic_score = float(
                    np.dot(
                        query_embedding,
                        doc_embedding
                    ) / denominator
                )

                # ==================================
                # KEYWORD SCORE
                # ==================================

                document_words = tokenize(doc)

                keyword_score = (
                    len(
                        query_words & document_words
                    ) / len(query_words)
                    if query_words else 0
                )

                # ==================================
                # COMBINED SCORE
                # ==================================

                combined_score = (
                    0.65 * semantic_score
                    + 0.35 * keyword_score
                )

                all_results.append({
                    "document": doc,
                    "similarity": semantic_score,
                    "keyword_score": keyword_score,
                    "combined_score": combined_score,
                    "source": collection_name,
                    "metadata": metadata
                })

        except Exception as error:

            print(
                f"Collection {collection_name} error: {error}"
            )

    # ======================================
    # RANK RESULTS
    # ======================================

    all_results.sort(
        key=lambda item: item["combined_score"],
        reverse=True
    )

    relevant_results = [
        item
        for item in all_results
        if item["combined_score"] >= MIN_SIMILARITY
    ][:TOP_K]

    # ======================================
    # DISPLAY RESULTS
    # ======================================

    print("\nRelevant Retrieved Results:\n")

    if not relevant_results:

        print(
            "No sufficiently relevant information found."
        )

        return []

    for index, result in enumerate(
        relevant_results,
        start=1
    ):

        print(f"\nResult {index}")

        print("Source:", result["source"])

        print(
            "Semantic Similarity:",
            round(result["similarity"], 4)
        )

        print(
            "Keyword Score:",
            round(result["keyword_score"], 4)
        )

        print(
            "Combined Score:",
            round(result["combined_score"], 4)
        )

        print("Metadata:", result["metadata"])

        print("Context:")
        print(result["document"])

        print("-" * 60)

    # Preserve existing return format.
    return [
        result["document"]
        for result in relevant_results
    ]


# ==========================================
# DIRECT TEST
# ==========================================

if __name__ == "__main__":

    question = input("Enter your question: ")

    retrieved_context = retrieve_context(question)

    print("\nFinal Retrieved Context:")
    print(retrieved_context)