# 第7回 解答

## 演習

- STEP 3 の plan の最後の行：Plan: 36 to add, 0 to change, 0 to destroy.
- STEP 3 の plan のうち、`aws_lambda_function.chat` のブロック（`# aws_lambda_function.chat will be created` の行から、対応する `}` まで）：

```text
# aws_lambda_function.chat will be created
  + resource "aws_lambda_function" "chat" {
      + architectures                  = (known after apply)
      + arn                            = (known after apply)
      + code_sha256                    = (known after apply)
      + filename                       = "./.build/chat_lambda.zip"
      + function_name                  = "simplechat-chat"
      + handler                        = "index.lambda_handler"
      + id                             = (known after apply)
      + invoke_arn                     = (known after apply)
      + last_modified                  = (known after apply)
      + memory_size                    = 128
      + package_type                   = "Zip"
      + publish                        = false
      + qualified_arn                  = (known after apply)
      + qualified_invoke_arn           = (known after apply)
      + region                         = "us-east-1"
      + reserved_concurrent_executions = -1
      + response_streaming_invoke_arn  = (known after apply)
      + role                           = (known after apply)
      + runtime                        = "python3.14"
      + signing_job_arn                = (known after apply)
      + signing_profile_version_arn    = (known after apply)
      + skip_destroy                   = false
      + source_code_hash               = "97za2F2JQ5p2DkQFhVZZKgsRebHPG5rElraaqnXIPoM="
      + source_code_size               = (known after apply)
      + tags_all                       = {
          + "Environment" = "Dev"
          + "ManagedBy"   = "Terraform"
          + "Project"     = "simplechat"
        }
      + timeout                        = 30
      + version                        = (known after apply)

      + environment {
          + variables = {
              + "MODEL_ID"                = "us.amazon.nova-lite-v1:0"
              + "SHARED_BEDROCK_ROLE_ARN" = "arn:aws:iam::<ACCOUNT_ID>:role/simplechat-shared-bedrock"
            }
        }

      + ephemeral_storage (known after apply)

      + logging_config (known after apply)

      + tracing_config (known after apply)
    }
```

- STEP 4 の apply の最後の行：Apply complete! Resources: 36 added, 0 changed, 0 destroyed.
- STEP 4 の `cloudfront_distribution_id`：E9D36C26DBFJ0
- STEP 5 のログイン前の API の結果（`curl` の 1 行目）：HTTP/2 401
- STEP 5 の Lambda のログ（STEP 5 の手順 7 のコマンドで表示された行）：

```text
2026-12-07T02:50:25.158000+00:00 2026/12/07/[$LATEST]260fab9a61e84cf28362772fb79caf69 Using model: us.amazon.nova-lite-v1:0
2026-12-07T02:50:27.727000+00:00 2026/12/07/[$LATEST]260fab9a61e84cf28362772fb79caf69 Bedrock response: {"output": {"message": {"content": [{"text": "ドラえもんは、日本の漫画家藤本弘（…中略…）広く親しまれています。"}], "role": "assistant"}}, "stopReason": "end_turn", "usage": {"inputTokens": 5, "outputTokens": 368, "totalTokens": 373, "cacheReadInputTokenCount": 0, "cacheWriteInputTokenCount": 0}}
2026-12-07T02:50:27.740000+00:00 2026/12/07/[$LATEST]260fab9a61e84cf28362772fb79caf69 REPORT RequestId: f3787524-f81b-46b2-bddf-50f6a54597f6 Duration: 4439.80 ms Billed Duration: 4785 ms Memory Size: 128 MB Max Memory Used: 90 MB Init Duration: 344.24 ms
```

- 気づき・疑問：
  - ログイン前の curl は 401（UnauthorizedException）で、API Gateway が Cognito のトークンを検証して止めているため、Lambda のログには何も残らなかった。認証を Lambda の手前で行うので、不正な呼び出しには Lambda・Bedrock の料金がかからない。
  - 回答の Markdown（`###`、`**`）が画面でそのまま表示された。モデルは Markdown で返すが、フロントエンドが整形していない。
  - 「ドラえもん」への回答に事実の誤りがあった（連載誌を『週刊少年サンデー』としているが、実際は小学館の学習雑誌）。軽量モデルはもっともらしい誤りを返すことがある。
  - Billed Duration（4785 ms）は Duration（4439.80 ms）と Init Duration（344.24 ms）の合計で、コールドスタートの時間も課金される。

## 宿題

- どこまで進んだか：基礎 / 実装 / 発展1 / 発展2（2-1・2-2 とも完了）
- やったこと：演習の STEP 1〜6 を行い、ログ・公開範囲・構成を確認して月額を試算した。
- 基礎の記録：
  - 動作：2026-12-07 02:50 UTC に「ドラえもん」と1回質問。ログの `Using model: us.amazon.nova-lite-v1:0`（自分のアカウントの Bedrock。共有ロールへの切り替えは無し）。`usage` は inputTokens=5・outputTokens=368、`stopReason` は end_turn。REPORT は Duration 4439.80 ms（Init Duration 344.24 ms のコールドスタートあり）、Max Memory Used 90 MB / 128 MB。
  - 公開範囲：
    - 画面（CloudFront の URL）：URL を知っていれば誰でも HTML・JS を取得できるが、ログインしないとチャットは使えない。
    - API（API Gateway の POST /chat）：Cognito のトークンが無いと 401（curl で確認）。Lambda も呼ばれない。CORS のプリフライト（OPTIONS）だけは認証なし。
    - サインアップ：画面からはできない。`allowed_emails` に書いた自分のアドレスだけが Terraform で作られ、招待メールの仮パスワードでログインできる。
  - 構成：
    | 役割 | リソース |
    |---|---|
    | 画面の配信（CDN） | aws_cloudfront_distribution.website |
    | 画面ファイルの保存 | aws_s3_bucket.website（＋ aws_s3_object の画面ファイル群） |
    | 利用者の認証 | aws_cognito_user_pool.chatbot / aws_cognito_user_pool_client.chatbot / aws_cognito_user |
    | API の入口 | aws_api_gateway_rest_api.chatbot / aws_api_gateway_authorizer.cognito / aws_api_gateway_stage.prod |
    | アプリの処理 | aws_lambda_function.chat（実行ロール aws_iam_role.chat_lambda） |
    | 回答の生成 | Bedrock（aws_iam_role_policy.chat_lambda_bedrock で InvokeModel を許可） |
    | ログ | aws_cloudwatch_log_group.chat_lambda（保持 7 日） |
  - 月額試算（無料利用枠を引く前）：
    - 前提：利用者 100 人 × 1 日 10 回 × 20 日 = 20,000 回／月。1 回あたり入力 5・出力 368 トークン（ログの usage）。
    - 単価（Amazon Nova Lite、us-east-1）：入力 $0.06／100 万トークン、出力 $0.24／100 万トークン。
    - 推論：20,000 ×（5 × 0.06 ＋ 368 × 0.24）÷ 1,000,000 ≒ **$1.77／月**。
    - 参考：Lambda は 128 MB × 約 4.4 秒 × 20,000 回 ≒ $0.19、API Gateway（REST）≒ $0.07。CloudFront・S3・CloudWatch Logs はごく小さい。
    - 会話を続けると履歴（最大 20 件）が入力に積み上がるので、入力トークンは大きく増え得る。
- AI ツールを使った箇所と、自分で確かめた範囲：Claude Code に手順の整理、エラーの切り分け、answer.md の下書き、月額の計算を手伝ってもらった。コマンドの実行、plan・apply・curl・ログの結果の確認、画面での動作確認は自分で行った。
- 気づき・疑問：
  - 同じモデル（Nova Lite）・同じ質問でも、temperature 0.7 のため回答の構成・長さ・正確さが毎回変わった（「ドラえもん」の連載誌を、1 回目は誤り、3 回目は正しく答えた）。1 回ずつの比較ではモデルの差か偶然の差か区別しきれない。
  - 画面ではエラーが出なくても、回答が途中で切れていたり（stopReason が max_tokens）、事実が誤っていたりした。公開後の品質は、ログの stopReason やトークン数とあわせて見ないと分からない。
  - カナリアの判断は、送る入力と見る指標で決まる。2-1 では「Hello」だけで確かめたため、長い回答で切れる Micro の弱点を見逃して切り替えた。2-2 では、Green の欠陥（maxTokens 16）がどの回答にも出るので、stopReason を見れば確実に見つけられた。

### 実装 の記録

- 変更したところと理由：`terraform.tfvars` の `model_id` を `us.amazon.nova-lite-v1:0` から `us.amazon.nova-micro-v1:0` に変更した。単価が安い軽量モデルに変えると、回答の品質・長さ・速度・費用がどう変わるかを確かめるため。
- plan の差分（最後の行と、変わるリソース）：`Plan: 0 to add, 1 to change, 0 to destroy.`。変わるのは `aws_lambda_function.chat`（update in-place）の環境変数 `MODEL_ID` だけ（`"us.amazon.nova-lite-v1:0" -> "us.amazon.nova-micro-v1:0"`）。ほかの 32 個の属性は変わらない。出力の `model_id` も同じく変わる。削除・置き換えは無し。
- 変更の前後の結果（同じ質問「ドラえもん」での違い）：
  | | Nova Lite（変更前） | Nova Micro（変更後） |
  |---|---|---|
  | ログの Using model | us.amazon.nova-lite-v1:0 | us.amazon.nova-micro-v1:0 |
  | inputTokens / outputTokens | 5 / 368 | 5 / 512 |
  | stopReason | end_turn | max_tokens |
  | Duration（Init Duration） | 4439.80 ms（344.24 ms） | 4726.10 ms（281.80 ms） |
  - Nova Micro は maxTokens（512）の上限に達して、回答が「誕生日は、4月15日と」で途中で切れた。画面ではエラーにならないので、ログの `stopReason` を見ないと切れたことに気づきにくい。
  - Nova Micro の回答は事実の誤りが多かった（実在しない「大山昇太」が登場、のび太を小学一年生としている、誕生日を4月15日としている）。Nova Lite も連載誌を誤っていたが、誤りの数は Micro のほうが多かった。
  - 応答時間はほぼ同じ（出力が長くなった分、Micro のほうがやや長い）。
  - 月額試算（基礎と同じ前提で 20,000 回／月）：Nova Micro の単価（入力 $0.035・出力 $0.14／100 万トークン）で 20,000 ×（5 × 0.035 ＋ 512 × 0.14）÷ 1,000,000 ≒ $1.44／月。単価は Lite の約 6 割だが、出力が長くなったので、月額は Lite（$1.77）の約 8 割にとどまった。
- 戻し方と、戻した結果：`terraform.tfvars` の `model_id` を `us.amazon.nova-lite-v1:0` に手で書き直した（tfvars は Git の管理外なので `git restore` では戻らない）。plan は `Plan: 0 to add, 1 to change, 0 to destroy.`（`MODEL_ID` が `nova-micro -> nova-lite`）で、apply した。その後の plan は `No changes.`。同じ質問を送り、ログで `Using model: us.amazon.nova-lite-v1:0`、outputTokens 285、stopReason end_turn、Duration 4489.42 ms を確認した（1回目の Lite は 368 トークンで、同じモデルでも長さが変わった）。
### 発展1 の記録
- 接続先と、使ったモデル：Gemini API（Google）、`gemini-3.5-flash-lite`。`terraform.tfvars` の `model_id` で渡し、Lambda の環境変数 `MODEL_ID` から URL に入れる。
- API の仕様（認証・リクエストとレスポンスの形）：
  - 呼び出し先：`POST https://generativelanguage.googleapis.com/v1beta/models/<モデル>:generateContent`（Python 標準の `urllib.request` で呼ぶ。追加パッケージなし）
  - 認証：ヘッダー `x-goog-api-key`（Bedrock は Lambda の実行ロール＝IAM）
  - リクエスト：`{"contents": [{"role": "user" | "model", "parts": [{"text": ...}]}], "generationConfig": {"maxOutputTokens", "temperature", "topP"}}`。画面とやりとりする会話の履歴は `assistant` のままにし、Gemini に送るときだけ `model` に変換した。
  - レスポンス：回答は `candidates[0].content.parts[*].text`、終わり方は `finishReason`、トークン数は `usageMetadata`。thinking モデルのため、parts に `thoughtSignature`（長い文字列）が付くので、ログからは外した。
  - タイムアウト：API Gateway の上限 29 秒より短い 25 秒にした。
- API キーの渡し方：Codespaces secret の `GEMINI_API_KEY` を、AWS CLI で Secrets Manager（`simplechat/gemini-api-key`）に保存した（Terraform を通さないので、キーが state に平文で残らない）。Terraform では `data "aws_secretsmanager_secret"` で ARN だけを読み、Lambda の実行ロールに、このシークレットだけを対象にした `secretsmanager:GetSecretValue` を付け、環境変数 `GEMINI_SECRET_ARN` で ARN を渡した。Lambda はキーを初回だけ読み、グローバル変数に入れて使い回す。plan は `Plan: 1 to add, 1 to change, 0 to destroy.`（`aws_iam_role_policy.chat_lambda_gemini_secret` の追加と、`aws_lambda_function.chat` の `source_code_hash`・環境変数の更新）。
- 観測した失敗と、その原因・修正の根拠：デプロイ後は 1 回で動いたので、Bedrock の形式のまま送った場合を curl で試して観測した。
  | 試したこと | 結果 | 原因・対応 |
  |---|---|---|
  | モデル ID を Bedrock のまま（`us.amazon.nova-lite-v1:0`）にする | 404 NOT_FOUND（`models/us.amazon.nova-lite-v1:0 is not found for API version v1beta`） | モデル名は接続先ごとに違う。`model_id` を `gemini-3.5-flash-lite` にした |
  | API キーのヘッダーを付けない | 403 | 認証の失敗。Lambda では Secrets Manager からキーを読んでヘッダーに付けた。Bedrock の 401 とは違い、Gemini は 403 を返した |
  | 履歴の役割を `assistant` のまま送る | 200（予想に反して成功） | 400 になると予想したが、現在の API は受け付けた。ただし仕様上の役割は `user`・`model` なので、仕様どおり `model` に変換している |
  - 同じ「ドラえもん」に対し、Gemini はドラえもんになりきって短く答え、Bedrock（Nova）は百科事典的な説明をした。同じ入力でも、モデルによって解釈が大きく違う。
- 動作の結果（Lambda のログなど）：
  ```text
  2026-12-07T03:45:48.892000+00:00 ... Using model: gemini-3.5-flash-lite
  2026-12-07T03:45:50.375000+00:00 ... Gemini response: {"candidates": [{"content": {"parts": [{"text": "はい！ぼく、ドラえもん！\n何か用かな？もしかして、ひみつ道具がほしいの？\n\n（ポケットをごそごそ……）\n\nさあ、何を出そうか？"}], "role": "model"}, "finishReason": "STOP", "index": 0}], "usageMetadata": {"promptTokenCount": 4, "candidatesTokenCount": 44, "totalTokenCount": 48, ...}, "modelVersion": "gemini-3.5-flash-lite"}
  2026-12-07T03:45:50.393000+00:00 ... REPORT ... Duration: 3399.99 ms Billed Duration: 3761 ms Memory Size: 128 MB Max Memory Used: 92 MB Init Duration: 360.56 ms
  ```
  - 画面の下の「Powered by Amazon Bedrock」は、Gemini に切り替えたあとも表示されたままだった。バックエンドの接続先を変えても、画面は知らないまま利用者に誤った情報を見せることになる。
- 元に戻した結果：`git restore simplechat/lambda/index.py simplechat/terraform/lambda.tf` でコードを戻し、`terraform.tfvars` の `model_id` を手で `us.amazon.nova-lite-v1:0` に戻した。plan は `Plan: 0 to add, 1 to change, 1 to destroy.`（Secrets Manager の権限の削除と、Lambda の更新）。apply 後、ログの `Using model: us.amazon.nova-lite-v1:0` を確認した。シークレット本体は残っているので、片付けのときに削除する。
### 発展2 の記録

- 2-1 判断の基準（Green を出す前に決めたもの）：
  - Green のエラー（ログの `Error:` 行）が 0 件
  - Green の応答時間（コールドスタートを除いた Duration の平均）が Blue の 2 倍を超えない
  - Green の回答が途中で切れていない（ログの `stopReason` が `max_tokens` でない）
  - 3 つすべてを満たせば切り替え、1 つでも満たさなければ切り戻す
  - Green の呼び出しが 3 件未満なら、もう 30 回呼んでから判断する
- 2-1 Green の変更：`terraform.tfvars` の `model_id` を `us.amazon.nova-lite-v1:0` から `us.amazon.nova-micro-v1:0` に変えた（1 か所だけ）。Blue はバージョン 1（nova-lite）、Green はバージョン 2（nova-micro）。
- 2-1 各段階の plan の最後の行（エイリアス化・カナリア・切り替え・切り戻し）：
  - エイリアス化：Plan: 3 to add, 3 to change, 2 to destroy.（エイリアス live の作成、API Gateway の呼び出し先の変更、許可とデプロイの置き換え、Lambda の publish = true。最初のバージョンは 1）
  - カナリア：Plan: 0 to add, 2 to change, 0 to destroy.（Lambda の MODEL_ID の変更でバージョン 2 を作成し、エイリアスの routing_config で 0.1 を振り分け）
  - 切り替え：Plan: 0 to add, 1 to change, 0 to destroy.（function_version "1" -> "2"、routing_config を削除）。30 回呼んで、すべて 2
  - 切り戻し：Plan: 0 to add, 1 to change, 0 to destroy.（function_version "2" -> "1"）。10 回呼んで、すべて 1
- 2-1 カナリアの結果（バージョンごとの回数、ログで見た違い）：canary_weight 0.1 で `live` を 30 回 × 2 セット呼んだ。1 セット目は v1 が 28 回・v2 が 2 回で、基準（Green 3 件未満なら追加）に従ってもう 30 回呼び、v1 が 27 回・v2 が 3 回。合計 v1 が 55 回・v2 が 5 回（約 8%）。ログでは、v1 は `Using model: us.amazon.nova-lite-v1:0`、v2 は `us.amazon.nova-micro-v1:0`。コールドスタートを除いた平均 Duration は v1 が 636.7 ms（54 件）、v2 が 383.7 ms（4 件）。Error はどちらも 0 件、stopReason はすべて end_turn（Hello への回答は約 32 トークン）。
- 2-1 切り替えたか、切り戻したか、その理由：基準の 3 つ（エラー 0 件、応答時間が Blue の 2 倍以下、max_tokens で切れない）をすべて満たしたので、v2 に切り替えた。その後、手順どおり切り戻しも行い、最終的に v1 に戻した。ただし、カナリアの質問が「Hello」だけで回答が短く、実装で見た Micro の弱点（長い回答で max_tokens に達して切れる）は、この確かめ方では表に出なかった。カナリアで送る入力が実際の利用を代表していないと、問題を見逃す。
- 2-1 切り戻しにかかった時間：plan と apply で 29.5 秒（time の real）。そのうち、エイリアスの書き換え自体は 1 秒で、残りは Terraform がすべてのリソースの状態を読み直す時間だった。古いバージョン 1 が残っているので、作り直さずにエイリアスの向き先を変えるだけで戻せた。`terraform.tfvars` の `model_id` は nova-micro のままだが、バージョンに設定が固定されているので、利用者には v1（nova-lite）が届く。
- 2-1 Terraform を通さずに切り戻したときの plan と、どちらにそろえたか：`aws lambda update-alias` でエイリアスを v2 に向けた（1.8 秒。Terraform を通した 29.5 秒より大幅に速い）。そのあとの `terraform plan` には、実物とコードのずれ `function_version = "2" -> "1"`（Plan: 0 to add, 1 to change, 0 to destroy.）が出た。コード（`stable_version = "1"`）のほうにそろえて apply し、`No changes.` を確認した。理由：CLI での変更は誰がなぜ行ったかが Git やレビューに残らないうえ、ずれたままにすると、次に別の目的で apply した人が意図せず上書きしてしまう。緊急時は CLI で素早く戻してもよいが、そのあと必ずどちらかにそろえる。正はレビューされたコードの側に置くべきだと考えた。
- 2-2 使った AI と、指示（貼り付け）：VS Code（Codespaces）の GitHub Copilot のエージェント（Copilot Fusion）。Agent mode は Interactive、Permissions は Manual permissions（コマンドの実行ごとに確認。Autopilot・Allow all・Assisted permissions は使わない）。指示：
  ```text
  simplechat の Lambda を、エイリアス live の重み付けで Blue/Green に切り替える作業を手伝ってください。
  作業するディレクトリは simplechat/terraform です。手順は lectures/07/problem.md の「2-1」と同じです。
  エイリアス化はすでに済んでいて、Blue はバージョン 1 です（terraform output chat_lambda_latest_version で確認できます）。
  シェルでは毎回 export AWS_PROFILE=lecture-practical-ai-engineering を実行してから AWS CLI と terraform を使ってください。

  Green の変更：simplechat/lambda/index.py の maxTokens を 512 から 16 にする（わざと小さくして、回答が途中で切れる Green にする）
  判断の基準：エラーが 0 件、応答時間（コールドスタートを除く）が Blue の 2 倍を超えない、回答が途中で切れない（ログの stopReason が max_tokens でない）。Green の呼び出しが 3 件未満なら追加で 30 回呼ぶ。

  次のルールを必ず守ってください。
  - 次の 3 か所では作業を止めて報告し、私が「承認」と書くまで先に進まない
    1. Green を出す terraform apply の前（plan の結果を報告する）
    2. カナリアの確認のあと（バージョンごとの回数・エラー・応答時間・stopReason を表にし、切り替えか切り戻しかを、理由とともに提案する）
    3. 切り替え（または切り戻し）の terraform apply の前
  - terraform apply には、私が承認した plan のファイルだけを渡す。-auto-approve は使わない
  - terraform destroy、terraform state のコマンド、force-unlock、AWS の設定の変更はしない
  - 変更してよいファイルは terraform.tfvars と simplechat/lambda/index.py だけ
  - アカウント ID・メールアドレス・トークンを報告に書かない
  - 分からないこと、想定と違うことがあれば、推測で進めずに止めて質問する
  ```
  途中で、AI が止まって質問した（下記）ので、「Blue は live が指している v1。v3 は model_id を戻したときに発行された v1 と同じ設定の版で、無視してよい。stable_version = "1" のまま、Green は maxTokens 16 の新しい版にする」と答えた。
- 2-2 ① デプロイの報告と、自分の判断：AI は index.py の maxTokens を 512→16、tfvars の canary_weight を 0.1 に変更し（stable_version は 1 のまま）、plan を自分の作業用フォルダに保存して（同名ファイルがあれば上書きせずに止める処理付き）、`Plan: 0 to add, 2 to change, 0 to destroy`、Lambda の更新で新バージョンを発行して live に 10% を振り分ける、削除・置き換えなし、と報告して apply の前で止まった。ただし、実行先のアカウントの確認は報告になかった。自分で git diff・tfvars・保存された plan（terraform show）・アカウントを確かめ、変更が maxTokens の 1 か所だけで、MODEL_ID が変わらないことを確認してから承認した。apply には承認した plan のファイルがそのまま渡された。
- 2-2 ② カナリアの状況の報告と、自分の判断：AI は live を 30 回呼び、次の表を出した。Green が 3 件あったので、追加の呼び出しは不要と判断した（基準どおり）。
  | バージョン | 呼び出し | エラー | 平均 Duration（コールドスタート除く） | stopReason |
  |---|---|---|---|---|
  | v1（Blue） | 27 | 0 | 606.24 ms | end_turn 27 件 |
  | v4（Green） | 3 | 0 | 454.35 ms | max_tokens 3 件 |
  「エラーと応答時間の基準は満たすが、Green の回答はすべて max_tokens で切れていて基準を満たさない」として、v1 への切り戻しを提案した。呼び出しのコマンド自体は回数と FunctionError しか数えていなかったが、そのあとログで stopReason まで確認していた。自分でもログの v4 の行を見て、回答が「…If you have any questions or need」で切れていること（outputTokens 16、stopReason max_tokens）を確かめ、切り戻しを承認した。
- 2-2 ③ 切り替えの報告と、自分の判断：AI は canary_weight を 0 に戻した切り戻しの plan を作り、`Plan: 0 to add, 1 to change, 0 to destroy`、変更は aws_lambda_alias.live だけで、v4 への重み付けを削除する（v1 は維持）、と報告して止まった。自分で tfvars と plan（routing_config が null になり、function_version は変わらない）を確かめて承認した。適用後、AI は live が v1 だけを指していること、10 回の呼び出しがすべて v1・エラー 0 件、terraform plan が No changes. であることを報告した。完了とした。
- 2-2 AI の誤り・ルールに反した動き、自分で行った 2-1 との違い：
  - 最初の確認で作業ディレクトリ（simplechat/terraform）を指定せずに terraform と aws コマンドを実行し、2 回失敗した（No configuration files、関数名が空で ParamValidation エラー）。AI は原因を自分で特定し、「AWS 側の変更はない」と報告してから、cd を付けて実行し直した。読み取りのコマンドだったので害はなかったが、変更を伴うコマンドで同じ間違いが起きると危ない。
  - 指示文で「Blue は terraform output chat_lambda_latest_version で確認できる 1」と書いたが、実際の output は最新の 3、エイリアスの向き先は 1 だった（指示した側のあいまいさ）。AI は get-alias と plan で実物を確かめて食い違いに気づき、推測で進めずに止まって選択肢を示した。「想定と違えば止めて質問する」は守られた。
  - ①で、実行先のアカウントが想定どおりかの報告がなかった（課題で求められている項目の抜け）。
  - 3 か所の承認の位置、承認した plan ファイルだけを apply に渡す、-auto-approve を使わない、変更してよいファイル以外を触らない、というルールは守られた。
  - 2-1 との違い：2-1 では自分で手順を 1 つずつ実行し、カナリアは「Hello」だけで判断して「切り替え」にした。2-2 では AI が集計・表づくり・判断の提案まで行い、人は各段階の報告に加えて、plan とログの実物を確かめることに集中できた。AI は plan を作業用フォルダに保存し、上書きを防ぐなど、2-1 の自分より慎重な手順を取った面もあった。一方で、AI は自分と同じ AWS の権限で動くので、実行確認のたびにコマンドを読む必要があり、確かめる手間はなくならなかった。
## 片付け

- 片付けの状況：済（2026-12-07）
- `terraform destroy` の最後の行：Destroy complete! Resources: 37 destroyed.（36 件＋発展2のエイリアス 1 件。Gemini のシークレット simplechat/gemini-api-key も aws secretsmanager delete-secret で削除し、Lambda・S3・CloudFront・Secrets Manager に残っていないことを確認した）
- state 用のバケットの削除（`delete-state-bucket.sh` の最後の行。バケット名に含まれるアカウント ID は伏せます）：バケット simplechat-tfstate-<ACCOUNT_ID>-us-east-1 を削除しました。