"""
从 data/menu.json 读取菜单，写入 Chroma 向量库（与 src/rag.py 一致）。
项目根目录执行: python scripts/build_vector_store.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.config import settings
from src.rag import MenuRAG
from src.storage import JsonStorage


def main() -> None:
    storage = JsonStorage(settings.menu_file, settings.order_file)
    items = storage.list_menu()
    rag = MenuRAG()
    n = rag.rebuild(items)
    print(f"已向量化并写入 {n} 条可售菜品 -> {settings.vector_db_dir}")


if __name__ == "__main__":
    main()
