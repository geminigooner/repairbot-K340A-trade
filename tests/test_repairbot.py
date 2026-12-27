import sys; sys.path.insert(0, ".")
from repairbot import classify, report, main

def test_rate_limit():
    f = classify(["HTTP 429 rate limit exceeded"])
    assert f and f[0].kind == "rate_limit" and f[0].questions and f[0].fixes

def test_auth_403():
    assert classify(["403 Resource not accessible by integration"])[0].kind == "auth"

def test_counts_and_order():
    f = classify(["timeout a", "timed out b", "404 not found"])
    assert f[0].kind == "timeout" and f[0].count == 2

def test_quiet_report():
    assert "All quiet" in report([])

def test_report_asks_and_suggests():
    r = report(classify(["Traceback: boom"]))
    assert "Questions for you" in r and "Things to try" in r and "changed nothing" in r

def test_main_exit_codes(tmp_path):
    good = tmp_path/"ok.log"; good.write_text("all good\n")
    bad = tmp_path/"bad.log"; bad.write_text("error: disk full\n")
    assert main([str(good)]) == 0
    assert main([str(bad)]) == 1
