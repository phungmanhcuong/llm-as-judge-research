"""Fetch public judge datasets from the Hugging Face datasets-server (stdlib only, Python 3.9).
python3 tools/fetch_data.py   -> data/<name>.jsonl"""
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

SETS = {
    'judgebench_gpt': ('ScalerLab/JudgeBench', 'default', 'gpt'),
    'mtbench_human': ('lmsys/mt_bench_human_judgments', 'default', 'human'),
    'gsm8k_test': ('openai/gsm8k', 'main', 'test'),
    'mtbench_gpt4': ('lmsys/mt_bench_human_judgments', 'default', 'gpt4_pair'),
    'rewardbench2': ('allenai/reward-bench-2', 'default', 'test'),
}
OUT = Path('data')


def get(url):
    for i in range(6):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return json.load(r)
        except Exception as e:  # rate limit or transient
            time.sleep(3 * (i + 1))
            err = e
    raise err


def fetch(name, ds, cfg, split):
    OUT.mkdir(exist_ok=True)
    p = OUT / f'{name}.jsonl'
    if p.exists():
        print(name, 'cached', sum(1 for _ in open(p)))
        return
    rows, off = [], 0
    while True:
        q = urllib.parse.urlencode(dict(dataset=ds, config=cfg, split=split, offset=off, length=100))
        d = get('https://datasets-server.huggingface.co/rows?' + q)
        batch = [r['row'] for r in d['rows']]
        rows += batch
        off += len(batch)
        if not batch or off >= d['num_rows_total']:
            break
        time.sleep(2.5)
    with open(p, 'w') as f:
        for r in rows:
            f.write(json.dumps(r) + '\n')
    print(name, len(rows), 'of', d['num_rows_total'])


if __name__ == '__main__':
    for name, (ds, cfg, split) in SETS.items():
        fetch(name, ds, cfg, split)
