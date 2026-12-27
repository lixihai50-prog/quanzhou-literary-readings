"""提取 DictTango 正常打开的 MDX 中的泉州单字注音。"""

import argparse
import csv
import json
import re
import sqlite3
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from html import unescape
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parent.parent
ENTRY_BREAK = re.compile(r'(?im)^\*\*\*\s*$|<hr\b[^>]*\bentry-divider\b[^>]*>')
PRONUNCIATION = re.compile(r'\b(普|厦|廈|漳|泉)(?:</span>)?\s*\[([^\]\r\n]*)\]')
SCAN = re.compile(r'/(?:zw|pre)/|class=["\']yema["\']|第\s*\[\d+\]\(entry://mnycd\d+\)', re.I)
CROSS_REFERENCE = re.compile(r'entry://|近义词|近義詞|反义词|反義詞')
READING_TABLE = "闽南方言大词典_泉州纯注音文白.tsv"
CLASSIFICATION_TABLE = "闽南方言大词典_单字条目分类.tsv"


class DictTango:
    """DictTango 1.7 的本地 MCP SSE 客户端。"""

    def __init__(self, url, stack):
        self.url = url
        self.stream = stack.enter_context(urlopen(url, timeout=90))
        event, endpoint = self.event()
        if event != "endpoint":
            raise RuntimeError("DictTango 未返回 MCP 消息地址")
        self.endpoint = urljoin(url, endpoint)
        if urlsplit(self.endpoint).netloc != urlsplit(url).netloc:
            raise RuntimeError("MCP 消息地址不在请求的本地服务上")
        self.request_id = 0
        self.post("initialize", {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {"name": "quanzhou-mdx-extract", "version": "1"},
        })
        self.post("notifications/initialized", notification=True)

    def event(self):
        kind, data = "message", []
        while line := self.stream.readline():
            line = line.decode("utf-8").rstrip("\r\n")
            if not line and data:
                return kind, "\n".join(data)
            if line.startswith("event:"):
                kind = line[6:].strip()
            if line.startswith("data:"):
                data.append(line[5:].lstrip())
        raise RuntimeError("DictTango 的 MCP 连接提前关闭")

    def post(self, method, params=None, notification=False):
        message = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            message["params"] = params
        if not notification:
            self.request_id += 1
            message["id"] = self.request_id
        request = Request(self.endpoint, json.dumps(message).encode("utf-8"),
                          {"Content-Type": "application/json"})
        with urlopen(request, timeout=90) as response:
            response.read()
        if notification:
            return None
        while True:
            kind, payload = self.event()
            if kind != "message":
                continue
            reply = json.loads(payload)
            if reply.get("id") == self.request_id:
                if reply.get("error"):
                    raise RuntimeError(reply["error"])
                return reply["result"]

    def lookup(self, char, dictionary_name):
        result = self.post("tools/call", {
            "name": "do_word_lookup_by_dictionary",
            "arguments": {"dictionaryName": dictionary_name, "word": char},
        })
        if result.get("isError"):
            raise RuntimeError(f"查询「{char}」失败：{result['content']}")
        return "\n***\n".join(block["text"] for block in result["content"]
                               if block["type"] == "text")


def get_keys(index):
    with sqlite3.connect(index.resolve().as_uri() + "?mode=ro&immutable=1", uri=True) as db:
        keys = [row[0] for row in db.execute(
            "SELECT DISTINCT Keyword FROM DictionaryKeyInfo WHERE length(Keyword) = 1"
        )]
    return sorted(keys)


def classify(text):
    counts = Counter()
    raw = []
    for part in ENTRY_BREAK.split(text):
        if not part.strip():
            continue
        fields = PRONUNCIATION.findall(part)
        if SCAN.search(part):
            counts["scan"] += 1
        elif fields and not CROSS_REFERENCE.search(part):
            counts["audio"] += 1
            raw.extend(unescape(value).strip() for label, value in fields
                       if label == "泉" and value.strip())
        else:
            counts["other"] += 1
    if counts["audio"]:
        label = ("注音、扫描图并存" if counts["scan"] else
                 "注音及其他" if counts["other"] else "只有注音")
    else:
        label = "含扫描图" if counts["scan"] else "其他"
    return label, counts, list(dict.fromkeys(raw))


def reading_layers(raw):
    def clean(value):
        return value.strip(" \t\r\n，,、；;")

    literary, separator, white = raw.replace("|", "∣").replace("｜", "∣").partition("∣")
    literary, *early_popular = literary.split("俗")
    white, *late_popular = white.split("俗")
    popular = "；".join(filter(None, map(clean, early_popular + late_popular)))
    return clean(literary), clean(white) if separator else "", popular


def extract(keys, url, name, workers):
    def batch(items):
        with ExitStack() as stack:
            client = DictTango(url, stack)
            results = []
            for index, char in enumerate(items, 1):
                results.append((char, *classify(client.lookup(char, name))))
                if index % 250 == 0:
                    print(f"从「{items[0]}」起的一批已查询 {index:,} / {len(items):,} 字",
                          file=sys.stderr, flush=True)
            return results

    with ThreadPoolExecutor(max_workers=workers) as pool:
        results = [item for response in pool.map(batch, (keys[i::workers] for i in range(workers)))
                   for item in response]
    return sorted(results)


def write_tables(folder, results):
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / READING_TABLE).open("w", encoding="utf-8-sig", newline="") as reading_file, \
         (folder / CLASSIFICATION_TABLE).open("w", encoding="utf-8-sig", newline="") as classification_file:
        readings = csv.writer(reading_file, delimiter="\t")
        classifications = csv.writer(classification_file, delimiter="\t")
        readings.writerow(("字头", "原标音", "文读", "白读", "俗音", "条目类别"))
        classifications.writerow(("查询字头", "归类", "纯注音记录", "扫描图记录", "其他记录", "纯注音条目的泉州音"))
        for char, label, counts, raw in results:
            classifications.writerow((char, label, counts["audio"], counts["scan"],
                                      counts["other"], "；".join(raw)))
            for value in raw:
                readings.writerow((char, value, *reading_layers(value), label))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("index", type=Path, help="DictTango 生成的同名 .ddb 索引")
    parser.add_argument("--name", default="闽南方言大词典", help="DictTango 里的词典名称")
    parser.add_argument("--url", default="http://localhost:16028/sse", help="本机 MCP 服务")
    parser.add_argument("--output", type=Path, default=ROOT / "data" / "comparison")
    parser.add_argument("--workers", type=int, choices=range(1, 7), default=2)
    parser.add_argument("--chars", help="只查询给定的字，用于检查词典或服务。请另指定输出目录")
    args = parser.parse_args()
    if urlsplit(args.url).hostname not in ("localhost", "127.0.0.1", "::1"):
        parser.error("请指定本机的 DictTango 服务")
    if args.chars and args.output == ROOT / "data" / "comparison":
        parser.error("试查时请另指定 --output")
    keys = sorted(set(args.chars)) if args.chars else get_keys(args.index)
    if not keys:
        parser.error("索引里没有单字字头")
    results = extract(keys, args.url, args.name, args.workers)
    if not any(item[3] for item in results):
        parser.error("未提取到泉州注音，请核对 DictTango 里的词典名称")
    write_tables(args.output, results)
    print(f"核查 {len(results):,} 个字头，写出 {sum(len(row[3]) for row in results):,} 行泉州注音")


if __name__ == "__main__":
    main()
