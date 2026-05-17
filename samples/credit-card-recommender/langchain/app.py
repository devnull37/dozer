from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any

import requests
from dotenv import load_dotenv
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI, OpenAIEmbeddings


BASE_DIR = Path(__file__).resolve().parent
CATALOG_PATH = BASE_DIR / "product_catalog.json"
CHROMA_DIR = BASE_DIR / ".chroma"


def load_rows(url: str) -> list[dict[str, Any]]:
    response = requests.get(url, timeout=30)
    response.raise_for_status()
    payload = response.json()
    if isinstance(payload, list):
        return payload
    for key in ("data", "rows", "items", "result"):
        value = payload.get(key)
        if isinstance(value, list):
            return value
    raise ValueError(f"Unsupported Dozer response shape: {type(payload)!r}")


def pick_customer(rows: list[dict[str, Any]], customer_id: int) -> dict[str, Any]:
    for row in rows:
        row_customer_id = int(row["customer_id"])
        if row_customer_id == customer_id:
            return row
    raise LookupError(f"customer_id {customer_id} was not found in the Dozer output")


def load_product_docs() -> list[Document]:
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    documents: list[Document] = []
    for item in catalog:
        body = "\n".join(
            [
                f"Card: {item['name']}",
                f"Annual fee: {item['annual_fee']}",
                f"Ideal customer: {item['ideal_customer']}",
                f"Benefits: {', '.join(item['benefits'])}",
                f"Description: {item['description']}",
            ]
        )
        documents.append(Document(page_content=body, metadata={"id": item["id"], "name": item["name"]}))
    return documents


def build_vector_store() -> Chroma:
    embeddings = OpenAIEmbeddings(model=os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small"))
    return Chroma.from_documents(
        documents=load_product_docs(),
        embedding=embeddings,
        persist_directory=str(CHROMA_DIR),
    )


def summarize_transactions(rows: list[dict[str, Any]]) -> str:
    if not rows:
        return "No recent transactions were returned from Dozer."
    lines = []
    for row in rows[:5]:
        amount = float(row["amount_cents"]) / 100.0
        lines.append(
            f"- {row['transaction_ts']}: {row['merchant']} ({row['category']}) for AED {amount:.2f}"
        )
    return "\n".join(lines)


def build_prompt() -> ChatPromptTemplate:
    return ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "You are a credit card product advisor. Use the customer profile, the recent transaction feed, and the retrieved product catalog to recommend exactly one card.",
            ),
            (
                "human",
                "Customer profile:\n{customer_profile}\n\nRecent transactions:\n{recent_transactions}\n\nRetrieved products:\n{retrieved_products}\n\nWrite a short recommendation with the product name, why it fits, and one risk or tradeoff.",
            ),
        ]
    )


def main() -> None:
    load_dotenv()

    parser = argparse.ArgumentParser(description="Dozer + LangChain credit card recommender")
    parser.add_argument("--customer-id", type=int, required=True)
    parser.add_argument(
        "--profile-url",
        default=os.getenv("DOZER_PROFILE_URL", "http://localhost:8080/customer_profile_enriched"),
    )
    parser.add_argument(
        "--transactions-url",
        default=os.getenv("DOZER_TRANSACTIONS_URL", "http://localhost:8080/recent_transactions"),
    )
    args = parser.parse_args()

    profile_rows = load_rows(args.profile_url)
    transaction_rows = load_rows(args.transactions_url)
    customer = pick_customer(profile_rows, args.customer_id)
    customer_transactions = [
        row for row in transaction_rows if int(row["customer_id"]) == args.customer_id
    ]

    store = build_vector_store()
    search_query = " ".join(
        [
            customer["current_card"],
            customer["income_band"],
            customer["city"],
            summarize_transactions(customer_transactions),
        ]
    )
    retrieved_docs = store.similarity_search(search_query, k=2)
    retrieved_products = "\n\n".join(doc.page_content for doc in retrieved_docs)

    prompt = build_prompt()
    llm = ChatOpenAI(
        model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        temperature=float(os.getenv("OPENAI_TEMPERATURE", "0.2")),
    )
    chain = prompt | llm
    response = chain.invoke(
        {
            "customer_profile": json.dumps(customer, indent=2),
            "recent_transactions": summarize_transactions(customer_transactions),
            "retrieved_products": retrieved_products,
        }
    )

    print("Customer profile from Dozer:\n")
    print(json.dumps(customer, indent=2))
    print("\nRecent transactions from Dozer:\n")
    print(summarize_transactions(customer_transactions))
    print("\nRetrieved products from Chroma:\n")
    print(retrieved_products)
    print("\nRecommendation:\n")
    print(response.content)


if __name__ == "__main__":
    main()
