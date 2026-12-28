"""Tạo lại search_text/skills/embedding cho CV đã parse. Chạy sau khi thêm key embedding."""

from app.repositories import cv_repository
from app.services.indexing import build_index


def main() -> None:
    rows = cv_repository.list_all_parsed()
    embedded = 0
    for row in rows:
        index = build_index(row["parsed_json"], row["masked_text"])
        embedded += index.embedding is not None
        cv_repository.save_parsed(
            row["id"],
            row["masked_text"],
            row["parsed_json"],
            row["years_experience"],
            row["location"],
            skills=index.skills,
            education_level=index.education_level,
            search_text=index.search_text,
            embedding=index.embedding,
            embedding_model=index.embedding_model,
        )
    print(f"Đã index {len(rows)} CV, có embedding: {embedded}")


if __name__ == "__main__":
    main()
