"""搜索接口验证测试"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from vdb_engine import search


def test_search():
    print("=== 搜索接口测试 ===\n")
    passed = 0
    failed = 0

    # Test 1: 基础英文搜索
    print("1. 英文搜索 'Avago Technologies rating'")
    results = search("Avago Technologies rating 2010", top_k=3)
    if results and results[0]["score"] > 0.5:
        print(f"   PASS: {len(results)} 条结果, top score={results[0]['score']:.4f}")
        passed += 1
    else:
        print("   FAIL: 无结果或相关性过低")
        failed += 1

    # Test 2: 中文搜索
    print("2. 中文搜索 '半导体公司评级目标价'")
    results = search("半导体公司评级目标价", top_k=3)
    if results and len(results) > 0:
        print(f"   PASS: {len(results)} 条结果, top score={results[0]['score']:.4f}")
        passed += 1
    else:
        print("   FAIL: 无结果")
        failed += 1

    # Test 3: 按类型过滤
    print("3. 按 content_type='event' 过滤")
    results = search("insider selling shares", top_k=3, content_type="event")
    if results and all(r["content_type"] == "event" for r in results):
        print(f"   PASS: {len(results)} 条结果, 全部为 event 类型")
        passed += 1
    else:
        print("   FAIL: 过滤未生效或无结果")
        failed += 1

    # Test 4: 结果字段完整性
    print("4. 结果字段完整性检查")
    results = search("stock price", top_k=1)
    if results:
        r = results[0]
        required = ["doc_id", "content_type", "text", "text_zh", "source_file", "score"]
        missing = [k for k in required if k not in r]
        if not missing:
            print(f"   PASS: 所有字段齐全")
            passed += 1
        else:
            print(f"   FAIL: 缺少字段 {missing}")
            failed += 1
    else:
        print("   FAIL: 无结果")
        failed += 1

    print(f"\n=== 结果: {passed} passed, {failed} failed ===")
    return failed == 0


if __name__ == "__main__":
    success = test_search()
    sys.exit(0 if success else 1)
