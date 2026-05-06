"""批量导入 Archive 目录下的文档到 VDB"""

import json
import os
import sys

from vdb_engine import get_engine


def load_and_import(archive_dir: str = "Archive"):
    """遍历 Archive 目录，将所有 JSON 文档导入 VDB"""
    engine = get_engine()
    imported = 0
    errors = 0

    for doc_id_dir in sorted(os.listdir(archive_dir)):
        doc_path = os.path.join(archive_dir, doc_id_dir)
        if not os.path.isdir(doc_path):
            continue

        # 查找 JSON 文件
        json_file = None
        for root, dirs, files in os.walk(doc_path):
            for f in files:
                if f.endswith('.json'):
                    json_file = os.path.join(root, f)
                    break
            if json_file:
                break

        if not json_file:
            print(f"[SKIP] {doc_id_dir}: no JSON file found")
            continue

        try:
            with open(json_file, 'r', encoding='utf-8') as f:
                data = json.load(f)

            summary = data.get("summary", "")
            summary_zh = data.get("summary-zh", "")
            events = data.get("events", [])
            events_zh = data.get("events-zh", [])

            # 找到对应的 md 文件路径
            md_file = json_file.replace('.json', '.md')
            source_file = md_file if os.path.exists(md_file) else json_file

            result = engine.insert(
                doc_id=doc_id_dir,
                summary=summary,
                summary_zh=summary_zh,
                events=events,
                events_zh=events_zh,
                source_file=source_file,
            )
            imported += 1
            print(f"[OK] {doc_id_dir}: inserted {result['inserted']} records")

        except Exception as e:
            errors += 1
            print(f"[ERROR] {doc_id_dir}: {e}")

    print(f"\nDone. Imported: {imported}, Errors: {errors}")
    engine.close()


if __name__ == "__main__":
    archive_dir = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "Archive")
    load_and_import(archive_dir)
