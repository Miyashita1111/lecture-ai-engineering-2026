# 第6回 解答

## 演習

<!-- [tool call] の行は、表示された行をそのまま貼り付けてください。終わらなかった STEP は、空欄のままでかまいません。 -->

- STEP 1 のツールの名前：glossary_search_glossary
- STEP 2 の [tool call]：（未実行。Gemini API キーを使う --trace は今回実行していない）
- STEP 3 の [tool call]：（未実行。`--list-tools` で `fetch_fetch` が増えたことは確認）
- STEP 4 の [tool call]：（未実行。`--list-tools` で `aws_aws___search_documentation` など 5 個が増えたことは確認）
- 気づき・疑問：設定ファイルに 3 行足すだけで、モデルに見えるツールが 1 個 → 9 個（glossary 3・fetch 1・aws 5）に増えた。AWS のツール名は `aws_aws___search_documentation` のように、サーバー名の前置きとサーバー側の名前（`aws___…`）が二重になっていて、前置きのルールが見た目にも分かった。

## 宿題

<!-- 基礎・実装・発展のどれか1つに取り組めば完了です。 -->

- 取り組んだレベル：発展（基礎・実装・発展のすべてに取り組んだ）

### 基礎：get_lecture_summary を公開

- やったこと：`app/mcp_server.py` の TODO の下に `server.tool()(tools.get_lecture_summary)` を 1 行追加。エージェント側（`mcp_agent.py`・`mcp_servers.json`）は変えていない。
- 結果：
  - `--list-tools` に `glossary_get_lecture_summary`（引数 `{"lecture": integer}`）が増えた。
  - MCP クライアント（fastmcp）からサーバーを起動して `get_lecture_summary(lecture=2)` を呼び、第2回の要点（事前学習とファインチューニング、LoRA など）が返ることを確認した。エージェント経由の --trace（Gemini）は未実行。
  - `uv run pytest -q`：25 passed

### 実装：make_quiz を MCP で公開し、範囲外の引数に分かりやすいメッセージを返す

- やったこと：
  - 第3回で作った `make_quiz` を `app/tools.py` に移植・拡張し（`lecture` に加えて問題数 `num_questions`（1〜5）を追加）、`app/mcp_server.py` で公開した。
  - 範囲外のときは例外にせず、`[範囲外]` で始まる文章で「何が・なぜだめで・どう直せばよいか」を返すようにした。
    - `lecture < 1` → 「回は 1 以上の整数で指定します。確認問題を作れる回: 第1回、第2回、第3回、第4回、第6回」
    - 用語のない回（例：99、**5**）→ 作れる回の一覧と「この中から選び直してもらうよう伝えて。推測で作らない」という指示
    - `num_questions` が 1〜5 の外 → 指定できる範囲と、その回の用語数
  - テストを追加（`tests/test_tools.py` に 3 件、`tests/test_mcp_server.py` に「MCP 経由で公開され、範囲外のメッセージがツールの結果として戻る」1 件）。
- 結果：
  - `--list-tools` に `glossary_make_quiz`（引数 `lecture`, `num_questions`（default 1））が表示された。説明文の「1〜5」は docstring に書いた文章がそのまま渡っている。
  - MCP クライアント（fastmcp）からサーバーを stdio で起動し、MCP 経由でツールを直接呼んで、モデルに渡る内容（`isError` と本文）を確認した（Gemini の --trace は未実行）：

    ```text
    make_quiz({'lecture': 99}) isError=False -> [範囲外] 第99回の用語は用語集にないため、確認問題を作れません。確認問題を作れる回: 第1回、第2回、第3回、第4回、第6回。利用者には、この中から回を選び直してもらうよう伝えてください（存在しない回の問題を推測で作らないこと）。
    make_quiz({'lecture': 5}) isError=False -> [範囲外] 第5回の用語は用語集にないため、確認問題を作れません。確認問題を作れる回: 第1回、第2回、第3回、第4回、第6回。…
    make_quiz({'lecture': 2, 'num_questions': 10}) isError=False -> [範囲外] num_questions=10 は指定できません。問題の数は 1〜5 で指定します（第2回の用語は 12 語）。
    make_quiz({'lecture': 2, 'num_questions': 2}) isError=False -> {"lecture": 2, "quiz": [{"question": "「LoRA」とはどのような意味ですか？", …
    make_quiz({'lecture': 'abc'}) isError=True -> Error executing tool make_quiz: 1 validation error for make_quizArguments
    ```

  - 比較：自分で書いた範囲外メッセージは `isError=False`（正常な戻り値＝エージェントの `[tool return]`）で渡る。一方、型が違う引数（`"abc"`）は関数に届く前に MCP サーバー（SDK）の引数検証で弾かれ、`isError=True`・英語の検証エラーとして渡る（エージェントでは `[tool error]` として表示され、モデルに呼び直しが促される）。型の誤りは SDK が自動で拒否するが、「値として正しい型だが意味的に範囲外」はサーバー側で自分で文章を設計しないと分かりやすく伝わらない。
- 気づき：
  - 範囲外メッセージは `[tool return]`（正常な戻り値）としてモデルに渡る。例外を投げると `[tool error]`（RetryPromptPart）として渡り、モデルは「呼び直し」を促される。今回は「回を選び直すのは利用者」なので、呼び直しを促さない戻り値の文章で返す方を選んだ。
  - MCP ではツールがどこで動いていても、モデルに見えるのは「名前・説明文・引数・戻り値の文字列」だけ。範囲外の扱いは、サーバー側の戻り値の文章を設計することでしか伝えられない、というのが実感できた。
  - 用語集に第5回の用語がない（講義はあるのに作れない）ことに、範囲外メッセージを作る過程で気づいた。「範囲」はコード上の数値の範囲ではなくデータで決まる。

### 発展：Claude Code の MCP 設定方法を調べ、mcp_servers.json と比べる

- 調べた日：2026-11-30
- 参照した公式ドキュメント：https://code.claude.com/docs/en/mcp
- 使ったバージョン：Claude Code 2.1.143

| 項目 | 演習の `app/mcp_servers.json` | Claude Code |
|---|---|---|
| 設定を書く場所 | `app/mcp_servers.json`（このエージェント専用、`mcp_agent.py` が読む） | project：リポジトリ直下の `.mcp.json` ／ local・user：`~/.claude.json`。コマンド `claude mcp add` で書き込むのが基本 |
| コマンドで起動 | `"command": "uv", "args": [...]` | 同じく `command` / `args` / `env`。`claude mcp add <名前> -- <コマンド> [引数...]` で追加すると `"type": "stdio"` が付く |
| URL で接続 | `"url": "https://..."` だけで判定 | `"type": "http", "url": "..."`。**`type` が必要**（`url` だけだと stdio 扱いでエラーになると書かれている）。`claude mcp add --transport http <名前> <URL>`。`headers` で認証ヘッダ、OAuth は `/mcp` で認証 |
| 有効になる範囲 | このリポジトリのエージェントだけ | `--scope` で local（既定：このプロジェクト・自分だけ）／project（`.mcp.json`、git で共有）／user（自分の全プロジェクト）。同名は local > project > user の順で優先 |
| ツールの名前 | `glossary_search_glossary`（サーバー名 + `_`） | `mcp__glossary__search_glossary`（`mcp__` + サーバー名 + `__`） |
| 安全のしくみ | なし（書けばすぐ起動） | project の `.mcp.json` のサーバーは、対話セッションでは使う前に承認を求められる |
| 環境変数 | `env` を渡すだけ | `${VAR}` / `${VAR:-既定値}` を `command`・`args`・`env`・`url`・`headers` で展開できる |

- 自分で確かめたこと：作業用フォルダで次の 2 つを実行し、生成された `.mcp.json` と接続状態を確認した。

  ```bash
  claude mcp add --scope project glossary -- uv run --directory ~/lecture-ai-engineering-2026 python -m app.mcp_server
  claude mcp add --scope project --transport http aws https://knowledge-mcp.global.api.aws
  ```

  生成された `.mcp.json`（トップレベルの `"mcpServers"` は演習と同じ形）：

  ```json
  {
    "mcpServers": {
      "glossary": {
        "type": "stdio",
        "command": "uv",
        "args": ["run", "--directory", "/Users/yoko/lecture-ai-engineering-2026", "python", "-m", "app.mcp_server"],
        "env": {}
      },
      "aws": { "type": "http", "url": "https://knowledge-mcp.global.api.aws" }
    }
  }
  ```

  `claude mcp list` の結果：`glossary: ... ✓ Connected`、`aws: https://knowledge-mcp.global.api.aws (HTTP) ✓ Connected`。宿題で 3 ツールに増やした自作サーバーを、コードを変えずに Claude Code からもつなげた（講義の「MCP サーバーを使うメリット：複数から使える」を実際に確認）。
- 気づき・疑問：
  - 演習の形式は `"mcpServers"` という外枠が Claude Code と同じなので、ほぼそのまま移せる。違いは `type` の有無と、作業ディレクトリの扱い。演習ではリポジトリ内で起動する前提で `uv run python -m app.mcp_server` だけで動くが、Claude Code では別のフォルダから起動されるため `--directory` で場所を指定する必要があった。
  - `.mcp.json` を git で共有できるのは便利だが、clone しただけで任意のコマンドが起動できてしまう危険があるため、承認のしくみがあるのだと理解した。演習の `mcp_servers.json` には承認がないので、講義の補足（信頼できるサーバーか確かめる）は利用者に任されている。
