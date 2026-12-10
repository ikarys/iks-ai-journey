#!/usr/bin/env python3
"""Self-check for measure.py: python3 test_measure.py"""
from measure import catch_all, kind, oversized, parse_jscpd, parse_lizard_csv

assert kind("src/app.rs") == "code"
assert kind("web/src/Button.tsx") == "style"
assert kind("web/src/app.scss") == "style"
assert kind("node_modules/x/index.js") is None
assert kind("src/app.test.ts") is None
assert kind("README.md") is None
assert kind("crates/x/src/agent/tests.rs") is None
assert kind("crates/x/tests/api.rs") is None
assert kind("scripts/test_install.py") is None
assert kind("pkg/server_test.go") is None
assert kind("src/latest.rs") == "code"

hits = oversized({"a.rs": 401, "b.rs": 400, "c.css": 301, "d.tsx": 250}, 400, 300)
assert [h["file"] for h in hits] == ["a.rs", "c.css"], hits

assert catch_all(["src/utils.rs", "src/helpers/x.py", "src/user.rs", "web/common/a.ts"]) == \
    ["src/utils.rs", "src/helpers/x.py", "web/common/a.ts"]

rep = {"statistics": {"total": {"percentage": 3.1, "duplicatedLines": 120}},
       "duplicates": [{"lines": 9, "firstFile": {"name": "a.ts", "start": 1}, "secondFile": {"name": "b.ts", "start": 5}},
                      {"lines": 30, "firstFile": {"name": "c.ts", "start": 2}, "secondFile": {"name": "d.ts", "start": 7}}]}
dup = parse_jscpd(rep)
assert dup["percentage"] == 3.1 and dup["clones"][0] == {"lines": 30, "a": "c.ts:2", "b": "d.ts:7"}, dup
assert parse_jscpd(rep, ["web/a.ts", "web/b.ts"])["clones"][1]["a"] == "web/a.ts:1"
assert parse_jscpd({}) == {"percentage": None, "duplicated_lines": None, "clones": []}

csv_text = ("NLOC,CCN,token,PARAM,length,location,file,function,long_name,start,end\n"
            "40,22,300,3,45,run@1-45@a.py,a.py,run,run(x),1,45\n"
            "10,3,50,1,12,ok@50-62@a.py,a.py,ok,ok(),50,62\n")
assert parse_lizard_csv(csv_text) == [{"function": "run", "file": "a.py", "ccn": 22, "nloc": 40}]

print("ok")
