"""第3回: エージェントに持たせるツール。

ここに書いた関数の docstring と型ヒントが、そのままモデルへの「ツールの説明文」になる。
説明文を書き換えると、モデルがツールを使うかどうか・どんな引数で呼ぶかが変わる。
"""

import json
import random
from functools import cache
from pathlib import Path

from app.config import api_error_message

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
MAX_RESULTS = 3


@cache
def load_glossary() -> list[dict]:
    with open(DATA_DIR / "glossary.json", encoding="utf-8") as f:
        return json.load(f)["terms"]


def _normalize(text: str) -> str:
    return text.casefold().replace(" ", "").replace("　", "")


def _names(entry: dict) -> list[str]:
    return [_normalize(entry["term"]), _normalize(entry["id"])] + [
        _normalize(a) for a in entry["aliases"]
    ]


def search_glossary(query: str) -> str:
    """講座の用語集から用語を検索し、定義と、どの回で扱うかを返す。

    AIエンジニアリングの用語や、この講座（AIE2026）に固有の言葉について
    答える前に使うこと。query には調べたい用語を1つだけ入れる（例: "LoRA"）。
    """
    q = _normalize(query)
    if not q:
        return "検索語が空です。調べたい用語を1つ指定してください。"
    glossary = load_glossary()

    exact = [e for e in glossary if q in _names(e)]
    # 「r」のような短い別名が何にでも当たらないよう、名前側が短いものは除く
    partial = [
        e for e in glossary
        if e not in exact and any(q in n or (len(n) >= 3 and n in q) for n in _names(e))
    ]
    in_definition = [
        e for e in glossary
        if e not in exact and e not in partial and q in _normalize(e["definition"])
    ]
    hits = (exact + partial + in_definition)[:MAX_RESULTS]

    if not hits:
        return f"用語集に「{query}」は見つかりませんでした。"
    return json.dumps(
        [
            {
                "term": e["term"],
                "lecture": e["lecture"],
                "definition": e["definition"],
                "related": e["related"],
            }
            for e in hits
        ],
        ensure_ascii=False,
    )


def get_lecture_summary(lecture: int) -> str:
    """指定した回（1始まりの整数）の講義の要点を返す。

    「第3回では何を学ぶ？」のように、回の内容や関係を聞かれたときに使う。
    """
    path = DATA_DIR / "lectures" / f"{lecture:02d}.md"
    if not path.exists():
        available = sorted(p.stem for p in (DATA_DIR / "lectures").glob("*.md"))
        return f"第{lecture}回の要点はまだありません。用意されている回: {', '.join(available)}"
    return path.read_text(encoding="utf-8")


QUIZ_MAX_QUESTIONS = 5


def make_quiz(lecture: int, num_questions: int = 1) -> str:
    """指定した回（1始まりの整数）の用語集から用語を選び、確認問題と答えを返す。

    「第2回の確認問題を出して」「復習のクイズを3問ほしい」のように、理解度を確かめる問題を
    求められたときに使う。num_questions は問題の数（1〜5、既定は1）。
    用語の意味を説明するだけなら search_glossary を使う。
    """
    glossary = load_glossary()
    available = sorted({e["lecture"] for e in glossary})
    available_text = "、".join(f"第{n}回" for n in available)

    # 範囲外の引数は例外にせず、「何が・なぜだめで・どう直せばよいか」を文章で返す。
    # モデルはこの文章を読んで、利用者に伝えるか、引数を直して呼び直すかを決める。
    if lecture < 1:
        return (
            f"[範囲外] lecture={lecture} は回の番号として使えません。回は 1 以上の整数で指定します。"
            f"確認問題を作れる回: {available_text}。"
        )
    candidates = [e for e in glossary if e["lecture"] == lecture]
    if not candidates:
        return (
            f"[範囲外] 第{lecture}回の用語は用語集にないため、確認問題を作れません。"
            f"確認問題を作れる回: {available_text}。"
            "利用者には、この中から回を選び直してもらうよう伝えてください（存在しない回の問題を推測で作らないこと）。"
        )
    if not 1 <= num_questions <= QUIZ_MAX_QUESTIONS:
        return (
            f"[範囲外] num_questions={num_questions} は指定できません。"
            f"問題の数は 1〜{QUIZ_MAX_QUESTIONS} で指定します（第{lecture}回の用語は {len(candidates)} 語）。"
        )

    picked = random.sample(candidates, min(num_questions, len(candidates)))
    return json.dumps(
        {
            "lecture": lecture,
            "quiz": [
                {"question": f"「{e['term']}」とはどのような意味ですか？", "answer": e["definition"]}
                for e in picked
            ],
        },
        ensure_ascii=False,
    )


def search_materials(query: str) -> str:
    """第1〜3回の本講義資料を検索し、関連ページの本文・タイトル・ページ番号を返す。

    queryに調べたい内容を指定する。
    """
    from google.genai.errors import APIError
    import sqlite3
    from app.retrieval import search

    try:
        return json.dumps({"results": search(query)}, ensure_ascii=False)
    except (ValueError, FileNotFoundError, sqlite3.Error) as e:
        return json.dumps({"error": str(e), "results": []}, ensure_ascii=False)
    except APIError as e:
        return json.dumps({"error": api_error_message(e.code), "results": []}, ensure_ascii=False)


def browse_tree(node_id: str | None = None) -> str:
    """目次とページの先頭文を返す。ページIDを指定すると全文を返す。

    最初はnode_idを省略する。続いて返されたIDを指定して目次をたどる。
    """
    from app.retrieval import browse_tree as browse

    try:
        return json.dumps(browse(node_id), ensure_ascii=False)
    except (ValueError, OSError) as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


def search_graph(query: str) -> str:
    """資料を検索し、前後ページ・共通用語をたどって関連ページの本文と引用情報を返す。

    queryに調べたい内容を指定する。
    """
    import sqlite3
    from google.genai.errors import APIError
    from app.retrieval import search_graph as search

    try:
        return json.dumps(search(query), ensure_ascii=False)
    except (ValueError, OSError, sqlite3.Error) as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)
    except APIError as e:
        return json.dumps({"error": api_error_message(e.code)}, ensure_ascii=False)
