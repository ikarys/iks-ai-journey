"""Mine repeated coding-agent instructions from Claude Code transcripts.

Reads JSONL under ~/.claude/projects/*/*.jsonl (or --root), keeps real user
directives, clusters near-duplicate token sets, and prints a markdown triage
list. Tune with --days, --min-sessions, --threshold, or --all. Set MINE_LLM_URL
to add an optional semantic grouping pass through an OpenAI-compatible API.
"""
import argparse
import json
import os
import re
import sys
import unicodedata
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

CUES = (
    'always', 'never', 'dont', "don't", 'do not', 'don t', 'stop', 'again',
    'i told you', 'remember', 'should', 'must', 'instead', 'toujours',
    'jamais', 'arrete', 'ne pas', 'pas de', 'n oublie', 'oublie pas',
    'encore', 'je t ai dit', 'deja dit', 'il faut', 'faut', 'plutot',
    'au lieu',
)
STOPWORDS = {
    'the', 'and', 'for', 'that', 'this', 'with', 'you', 'your', 'from',
    'are', 'was', 'were', 'have', 'has', 'had', 'not', 'but', 'just',
    'like', 'into', 'les', 'des', 'une', 'pour', 'que', 'qui', 'est',
    'pas', 'dans', 'sur', 'avec', 'mais', 'tout', 'plus', 'sans', 'sous',
    'comme', 'faire', 'ce', 'ces',
}
LEXICAL_SUFFIX = ' (lexical; set MINE_LLM_URL for semantic grouping)'
PROMPT = (
    'These are messages a developer sent to coding agents. Find instructions or '
    'corrections that express the SAME durable working rule or preference (about '
    'how the agent should work, code, test, commit, communicate, design UI...) '
    'appearing in several messages. Ignore one-off task requests, questions, and '
    'feedback about a single specific screen or bug. Return ONLY a JSON array, no '
    'prose, of objects {"rule": "<one imperative English sentence>", "ids": '
    '[<message ids>]}. Each group needs at least 2 ids; an id may appear in only '
    'one group; return [] if none.'
)


def normalize(text):
    s = unicodedata.normalize('NFKD', str(text).lower())
    s = ''.join(ch for ch in s if not unicodedata.combining(ch))
    s = re.sub(r'[^a-z0-9]+', ' ', s)
    return re.sub(r'\s+', ' ', s).strip()


def tokens(text):
    return [w for w in normalize(text).split() if len(w) >= 3 and w not in STOPWORDS]


def is_directive(text):
    norm = normalize(text)
    return any(re.search(rf'(?<![a-z0-9]){re.escape(cue)}(?![a-z0-9])', norm) for cue in CUES)


def keep_text(text):
    s = text.strip()
    return bool(s) and not s.startswith('<') and not s.startswith('[Request interrupted') and len(text) <= 1000


def extract_messages(path):
    out = []
    session = path.stem
    project = path.parent.name
    try:
        fh = path.open('r', encoding='utf-8')
    except OSError:
        return out
    with fh:
        for line in fh:
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(obj, dict) or obj.get('type') != 'user' or obj.get('isMeta') is True:
                continue
            message = obj.get('message')
            content = message.get('content') if isinstance(message, dict) else None
            if isinstance(content, str):
                texts = [content]
            elif isinstance(content, list):
                texts = [p.get('text') for p in content if isinstance(p, dict) and p.get('type') == 'text' and isinstance(p.get('text'), str)]
            else:
                texts = []
            for text in texts:
                if keep_text(text):
                    out.append({'text': text, 'ts': obj.get('timestamp'), 'session': session, 'project': project})
    return out


def parse_ts(ts):
    if not ts:
        return None
    try:
        dt = datetime.fromisoformat(str(ts).replace('Z', '+00:00'))
    except ValueError:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def jaccard(a, b):
    union = a | b
    return len(a & b) / len(union) if union else 0.0


def cluster(messages, threshold, min_sessions=2):
    clusters = []
    reps = []
    for m in messages:
        toks = set(tokens(m['text']))
        if len(toks) < 3:
            continue
        best = None
        best_score = -1.0
        for i, rep in enumerate(reps):
            score = jaccard(toks, rep)
            if score > best_score:
                best_score = score
                best = i
        if best is not None and best_score >= threshold:
            clusters[best].append(m)
        else:
            reps.append(toks)
            clusters.append([m])
    return [c for c in clusters if len({m.get('session') for m in c}) >= min_sessions]


def _http_post(url, payload, headers):
    data = json.dumps(payload).encode('utf-8')
    req = urllib.request.Request(url, data=data, headers=headers, method='POST')
    with urllib.request.urlopen(req, timeout=1800) as resp:
        return json.loads(resp.read().decode('utf-8'))


def _http_get_json(url, headers):
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode('utf-8'))


def _headers(key):
    h = {'Content-Type': 'application/json'}
    if key:
        h['Authorization'] = f'Bearer {key}'
    return h


def _resolve_model(url, key):
    model = (os.environ.get('MINE_LLM_MODEL') or '').strip()
    if model:
        return model
    try:
        data = _http_get_json(url.rstrip('/') + '/models', _headers(key))
        return str(data['data'][0]['id'])
    except Exception:
        return ''


def _parse_content(content):
    text = (content or '').strip()
    if not text:
        raise ValueError('empty content')
    if text.startswith('```'):
        text = re.sub(r'^```[a-zA-Z]*\s*', '', text)
        text = re.sub(r'\s*```\s*$', '', text)
    start, end = text.find('['), text.rfind(']')
    if start == -1 or end == -1 or end <= start:
        raise ValueError('no JSON array')
    return json.loads(text[start:end + 1])


def semantic_groups(messages, url, model, key, post=None, min_sessions=2):
    if post is None:
        post = _http_post
    n = len(messages)
    lines = []
    for i, m in enumerate(messages, 1):
        text = re.sub(r'\s+', ' ', m.get('text', '')).strip()[:300]
        date = (m.get('ts') or '')[:10] or 'unknown'
        lines.append(f'{i}. [{m.get("project", "")} {date}] {text}')
    payload = {
        'model': model,
        'messages': [{'role': 'user', 'content': PROMPT + '\n\n' + '\n'.join(lines)}],
        'temperature': 0.2,
        'max_tokens': 16000,
    }
    chat_url = url.rstrip('/') + '/chat/completions'
    try:
        resp = post(chat_url, payload, _headers(key))
        content = resp['choices'][0]['message']['content']
        raw = _parse_content(content)
    except (urllib.error.URLError, TimeoutError, OSError, KeyError, IndexError, TypeError, ValueError) as exc:
        print(f'warning: semantic grouping failed ({exc}); using lexical clustering', file=sys.stderr)
        return None
    groups, used = [], set()
    for item in raw if isinstance(raw, list) else []:
        if not isinstance(item, dict):
            continue
        rule = item.get('rule')
        ids = item.get('ids')
        if not isinstance(rule, str) or not isinstance(ids, list):
            continue
        picked = []
        for x in ids:
            if isinstance(x, bool) or not isinstance(x, int):
                continue
            if 1 <= x <= n and x not in used:
                used.add(x)
                picked.append(messages[x - 1])
        if len(picked) < 2:
            continue
        if len({m.get('session') for m in picked}) < min_sessions:
            continue
        groups.append({'rule': rule, 'messages': picked})
    return groups


def render(groups, days, scanned, kept, lexical_note=''):
    lines = [
        f'# Repeated instructions (last {days} days)',
        '',
        f'Scanned {scanned} messages; directives kept {kept}; clusters reported {len(groups)}.{lexical_note}',
    ]
    if not groups:
        lines.extend(['', 'No repeated instructions found.'])
        return '\n'.join(lines)

    def key(g):
        msgs = g['messages']
        return (-len({m.get('session') for m in msgs}), -len(msgs))

    for g in sorted(groups, key=key):
        msgs = g['messages']
        sessions = len({m.get('session') for m in msgs})
        rule = g.get('rule')
        if rule:
            lines.extend([f'## {rule}', '', f'{sessions} sessions, {len(msgs)} messages'])
        else:
            lines.append(f'## {sessions} sessions, {len(msgs)} messages')
        lines.append('')
        for m in msgs[:3]:
            text = re.sub(r'\s+', ' ', m.get('text', '')).strip()[:200]
            ts = m.get('ts') or ''
            date = ts[:10] if ts else 'unknown'
            lines.append(f"- {text}  ({m.get('project', '')}, {date})")
        lines.append('')
        lines.append('Projects: ' + ', '.join(sorted({m.get('project', '') for m in msgs})))
        lines.append('')
    lines.append('Triage: turn a real rule into a durable one with /learn; ignore one-off requests.')
    return '\n'.join(lines)


def parse_args(argv):
    p = argparse.ArgumentParser(description='Mine repeated coding-agent instructions.')
    p.add_argument('--root')
    p.add_argument('--days', type=int, default=30)
    p.add_argument('--min-sessions', type=int, default=2)
    p.add_argument('--threshold', type=float, default=0.5)
    p.add_argument('--all', action='store_true')
    p.add_argument('--lexical', action='store_true')
    return p.parse_args(argv)


def main(argv=None, post=None):
    args = parse_args(argv)
    root = Path(args.root) if args.root else Path.home() / '.claude' / 'projects'
    messages = []
    if root.is_dir():
        for path in sorted(root.glob('*/*.jsonl')):
            messages.extend(extract_messages(path))
    cutoff = datetime.now(timezone.utc) - timedelta(days=args.days)
    window = []
    for m in messages:
        dt = parse_ts(m.get('ts'))
        if dt is None or dt >= cutoff:
            window.append(m)
    directives = window if args.all else [m for m in window if is_directive(m['text'])]
    directives.sort(key=lambda m: (m.get('ts') is None, m.get('ts') or ''))
    url = (os.environ.get('MINE_LLM_URL') or '').strip()
    key = os.environ.get('MINE_LLM_KEY') or ''
    groups = None
    if url and not args.lexical:
        model = _resolve_model(url, key)
        if model:
            print(f'grouping {len(directives)} candidates with {model}...', file=sys.stderr)
            groups = semantic_groups(directives, url, model, key, post=post, min_sessions=args.min_sessions)
        else:
            print('warning: could not resolve model; using lexical clustering', file=sys.stderr)
    if groups is None:
        groups = [{'rule': None, 'messages': c} for c in cluster(directives, args.threshold, args.min_sessions)]
    note = LEXICAL_SUFFIX if not url else ''
    print(render(groups, args.days, len(window), len(directives), note))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
