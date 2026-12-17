"""Run every test case and write test_results.json (used for the test-case table).

Usage:  python run_tests.py
"""
import importlib
import json
import sys
import time
import traceback

from tests.cases import REGISTRY

for mod in ("t_auth_menu_cart", "t_checkout_orders", "t_admin"):
    importlib.import_module(f"tests.{mod}")


def main():
    results, passed = [], 0
    for case in REGISTRY:
        start = time.perf_counter()
        try:
            actual = case["fn"]() or "As expected."
            status = "Pass"
            passed += 1
        except Exception as exc:                          # AssertionError or crash
            status = "Fail"
            actual = f"{type(exc).__name__}: {exc}"
            traceback.print_exc()
        ms = round((time.perf_counter() - start) * 1000)
        print(f"{case['id']:7} {status:5} {ms:5} ms  {case['title']}")
        row = {k: v for k, v in case.items() if k != "fn"}
        row.update(status=status, actual=actual, ms=ms)
        results.append(row)
    with open("test_results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"\n{passed}/{len(results)} test cases passed")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
