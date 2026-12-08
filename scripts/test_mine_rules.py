import contextlib
import importlib.util
import io
import json
import os
import tempfile

for _var in ("MINE_LLM_URL", "MINE_LLM_MODEL", "MINE_LLM_KEY"):
    os.environ.pop(_var, None)  # tests never reach a real endpoint
from pathlib import Path

SCRIPT = Path(__file__).resolve().with_name('mine-rules.py')
spec = importlib.util.spec_from_file_location('mine_rules', SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def write_jsonl(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8') as f:
        for row in rows:
            f.write(row + '\n')


def test_extract():
    with tempfile.TemporaryDirectory() as td:
        path = Path(td) / 'proj' / 'sess.jsonl'
        rows = [
            json.dumps({'type': 'user', 'message': {'content': 'hello'}, 'timestamp': '2026-01-01T00:00:00.000Z'}),
            json.dumps({'type': 'user', 'message': {'content': [{'type': 'text', 'text': 'list text'}, {'type': 'tool_result', 'content': 'ignored'}]}}),
            json.dumps({'type': 'user', 'isMeta': True, 'message': {'content': 'meta'}}),
            json.dumps({'type': 'user', 'message': {'content': '<command-name>ls</command-name>'}}),
            '{not json',
        ]
        write_jsonl(path, rows)
        msgs = mod.extract_messages(path)
        assert [m['text'] for m in msgs] == ['hello', 'list text']
        assert msgs[0]['session'] == 'sess'
        assert msgs[0]['project'] == 'proj'


def test_directive():
    assert mod.is_directive("n'oublie pas les tests")
    assert mod.is_directive('always run the linter')
    assert not mod.is_directive('hello there friend')


def test_cluster():
    msgs = [
        {'text': 'always run the tests before commit', 'ts': None, 'session': 's1', 'project': 'p'},
        {'text': 'always run tests before committing please', 'ts': None, 'session': 's2', 'project': 'p'},
        {'text': 'use french in the chat', 'ts': None, 'session': 's3', 'project': 'p'},
    ]
    clusters = mod.cluster(msgs, 0.5, 1)
    assert len(clusters) == 2
    assert clusters[0][0]['text'] == 'always run the tests before commit'
    assert len(clusters[0]) == 2
    assert clusters[1][0]['text'] == 'use french in the chat'


def run_main(root, post=None):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        mod.main(['--root', str(root), '--days', '100000'], post=post)
    return buf.getvalue()


def test_main():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        write_jsonl(root / 'projA' / 's1.jsonl', [json.dumps({'type': 'user', 'message': {'content': 'always run the tests before commit'}})])
        write_jsonl(root / 'projB' / 's2.jsonl', [json.dumps({'type': 'user', 'message': {'content': 'always run the tests before commit'}})])
        out = run_main(root)
        assert '2 sessions' in out
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        write_jsonl(root / 'projA' / 's1.jsonl', [json.dumps({'type': 'user', 'message': {'content': 'always run the tests before commit'}})])
        out = run_main(root)
        assert 'No repeated instructions found.' in out


def test_semantic_groups_valid():
    msgs = [
        {'text': 'always run tests', 'ts': '2026-01-01T00:00:00Z', 'session': 's1', 'project': 'p'},
        {'text': 'run tests always', 'ts': '2026-01-02T00:00:00Z', 'session': 's2', 'project': 'p'},
        {'text': 'use french', 'ts': '2026-01-03T00:00:00Z', 'session': 's3', 'project': 'p'},
    ]
    content = '```json\n[{"rule": "Always run tests.", "ids": [1, 2, 99]}, {"rule": "Dup.", "ids": [2, 3]}]\n```'
    def fake_post(url, payload, headers):
        return {'choices': [{'message': {'content': content}}]}
    groups = mod.semantic_groups(msgs, 'http://x/v1', 'm', '', post=fake_post)
    assert len(groups) == 1
    assert groups[0]['rule'] == 'Always run tests.'
    assert [m['text'] for m in groups[0]['messages']] == ['always run tests', 'run tests always']


def test_semantic_groups_garbage_falls_back():
    msgs = [
        {'text': 'always run tests', 'ts': '2026-01-01T00:00:00Z', 'session': 's1', 'project': 'p'},
        {'text': 'always run tests', 'ts': '2026-01-02T00:00:00Z', 'session': 's2', 'project': 'p'},
    ]
    def garbage_post(url, payload, headers):
        return {'choices': [{'message': {'content': 'not json at all'}}]}
    err = io.StringIO()
    with contextlib.redirect_stderr(err):
        result = mod.semantic_groups(msgs, 'http://x/v1', 'm', '', post=garbage_post)
    assert result is None
    assert 'warning' in err.getvalue()
    lexical = [{'rule': None, 'messages': c} for c in mod.cluster(msgs, 0.5, 1)]
    assert lexical and len(lexical[0]['messages']) == 2


def test_main_lexical_suffix():
    old = os.environ.pop('MINE_LLM_URL', None)
    try:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write_jsonl(root / 'projA' / 's1.jsonl', [json.dumps({'type': 'user', 'message': {'content': 'always run the tests before commit'}})])
            write_jsonl(root / 'projB' / 's2.jsonl', [json.dumps({'type': 'user', 'message': {'content': 'always run the tests before commit'}})])
            out = run_main(root)
            assert mod.LEXICAL_SUFFIX in out
    finally:
        if old is not None:
            os.environ['MINE_LLM_URL'] = old


if __name__ == '__main__':
    test_extract()
    test_directive()
    test_cluster()
    test_main()
    test_semantic_groups_valid()
    test_semantic_groups_garbage_falls_back()
    test_main_lexical_suffix()
    print('ok')
