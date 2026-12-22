from pathlib import Path


def load_sections(folder: str = "data/lore") -> list[dict]:
    """'## 제목' 하나를 조각 하나로 읽는다. '- 공개: X' 줄은 메타데이터가 된다."""
    sections = []
    for path in sorted(Path(folder).glob("*.md")):
        for block in path.read_text(encoding="utf-8").split("\n## ")[1:]:
            title, unlock_line, *body = block.strip().split("\n")
            if not unlock_line.startswith("- 공개: "):
                raise ValueError(f"{path.name} '{title}': 공개 줄이 없음")
            sections.append({
                "text": f"{title}\n" + "\n".join(body).strip(),
                "metadata": {"title": title, "source": path.name,
                             "unlock": unlock_line.removeprefix("- 공개: ").strip()},
            })
    return sections


def to_documents(sections: list[dict]):
    from langchain_core.documents import Document
    return [Document(page_content=s["text"], metadata=s["metadata"]) for s in sections]


def unlock_filter(clues: list[str], ending: bool = False) -> dict:
    """Chroma 검색에 넘길 필터. 아직 못 얻은 비밀은 검색되지 않는다."""
    allowed = ["start", *clues] + (["ending"] if ending else [])
    return {"unlock": {"$in": allowed}}
