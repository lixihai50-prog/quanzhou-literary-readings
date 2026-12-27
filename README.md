# 泉州文读与中古音对应关系

从《广韵》音韵地位推导泉州文读。文字版按声母、十六摄韵母和声调列出对应，标明优势韵母、字数、声组分流与文读例字。 [阅读归派全文](docs/11_泉州文读与中古音对应关系.md) · [下载韵母汇总 TSV](data/泉州文读韵母归派汇总.tsv) · [完整材料清单](材料清单.md)

## 直接使用

将 [泉州文读 JavaScript 方案](web/quanzhou_dictionary_scheme.js) 全文粘贴到切韵音系推导器的空白方案中，应用后可输入 `學(匣二江入)卓(知二江入)哥(見開一歌平)`。预期结果依次为 `hak⁸`、`tɔk⁷`、`kɔ¹`。 [切韵音系推导器](https://nk2028.shn.hk/tshet-uinh-deriver/)

使用 Python 3.13 可在仓库根目录推导单字。 [Python 推导程序](src/derive.py) · [规则表](model/rules_model_dictionary.json)

```sh
python -X utf8 src/derive.py --model model/rules_model_dictionary.json 匣 二 江 江 入 開 全濁
```

文字版呈现词典实录及统计优势，推导程序为每个地位择一输出。文字版按所用词典的单字调号合记去声，程序沿用八个历史调号的输出约定。两处调号口径请分别引用。

## 重建 JavaScript 方案并验证

使用 Python 3.13 和 Node.js 22。运行这两步只需要本仓库的发布文件。校验脚本用随附的切韵库测试「學」「卓」「哥」，并遍历库中 3,804 个音韵地位。

```sh
python -X utf8 src/stage3_build_web.py --model model/rules_model_dictionary.json --scheme-output web/quanzhou_dictionary_scheme.js
node src/verify/verify_dictionary_scheme.js
```

## 重跑资料整理与规则统计

### 从 MDX 提取泉州单字注音

在 DictTango 中载入随仓库提供的 [《闽南方言大词典》MDX 主文件](data/raw/闽南方言大词典.mdx)，开启应用设置里的本机 MCP 服务。使用 DictTango 建好的同名 `.ddb` 索引，运行 [提取脚本](src/extract_dict_tango.py)。脚本枚举索引里的单字字头，通过 DictTango 读取注音，输出泉州文读、白读和俗音。首次复跑建议指定单独的输出目录，方便与随附的 [分栏原表](data/comparison/闽南方言大词典_泉州纯注音文白.tsv) 对照。

```sh
python -X utf8 src/extract_dict_tango.py "本地词典目录/闽南方言大词典.ddb" --output "check-mdx"
```

默认词典名是「闽南方言大词典」，本机服务地址是 `http://localhost:16028/sse`。如在应用里改过名称或端口，可用 `--name` 和 `--url` 指定。全量提取要遍历数千个字头，运行期间保持 DictTango 打开。扫描图和音频所用的配套资源包见 [原下载帖](https://forum.freemdict.com/t/topic/3051)。

### 从泉州注音表重跑《广韵》配对

仓库随附[泉州文读、白读和俗音分栏 TSV](data/comparison/闽南方言大词典_泉州纯注音文白.tsv)。运行下列命令会下载指定版本的 OpenCC 简繁字表，用随附《广韵》原始资料重做配对，并在 `data/comparison/` 生成逐字配对表，在 `docs/` 生成统计报告。按原输入预计得到 2,345 个单一地位字头、2,530 条配对。

```sh
python -X utf8 src/analyze_quanzhou_dictionary.py
```

发布的文字版包含人工编排、例字和说明。上述分析程序重算其数据依据，输出的是分析报告。

### 从新旧字表重算推导规则

使用随附的分栏 TSV。若要重估与本项目相同的规则，还需自行准备当时使用的旧泉州音表，放入 `data/raw/quanzhou.tsv`。版本比对方式见[数据说明](data/README.md#旧泉州音表)。随附的旧规则表提供复评时使用的基线和声调对应。准备好输入后，下列命令生成新的规则表与复评报告，再将规则表转成可载入网页的方案。

```sh
node src/verify/stage2k_enum.js
python -X utf8 src/build_step1.py
python -X utf8 src/build_quanzhou_v2.py
python -X utf8 src/build_aligned_v2.py
python -X utf8 src/evaluate_dictionary_rules.py
python -X utf8 src/stage3_build_web.py --model model/rules_model_dictionary.json --scheme-output web/quanzhou_dictionary_scheme.js
node src/verify/verify_dictionary_scheme.js
```

《广韵》字表、反切表、切韵库以及外部词典各有来源与使用条件。发布文件的来源、输入格式和用于比对版本的 SHA-256 指纹见 [数据说明](data/README.md)。
