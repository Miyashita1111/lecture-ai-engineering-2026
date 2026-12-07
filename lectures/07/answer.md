# 第7回 解答

## 演習

- STEP 3 の plan の最後の行：Plan: 36 to add, 0 to change, 0 to destroy.
- STEP 3 の plan のうち、`aws_lambda_function.chat` のブロック（`# aws_lambda_function.chat will be created` の行から、対応する `}` まで）：

```text
ここに Lambda のブロックを貼る（手順3）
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

- どこまで進んだか：基礎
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

- 接続先と、使ったモデル：
- API の仕様（認証・リクエストとレスポンスの形）：
- API キーの渡し方：
- 観測した失敗と、その原因・修正の根拠：
- 動作の結果（Lambda のログなど）：
- 元に戻した結果（発展2 に進む場合。plan の最後の行と、ログの `Using model:`）：

### 発展2 の記録

- 2-1 判断の基準（Green を出す前に決めたもの）：
- 2-1 Green の変更：
- 2-1 各段階の plan の最後の行（エイリアス化・カナリア・切り替え・切り戻し）：
- 2-1 カナリアの結果（バージョンごとの回数、ログで見た違い）：
- 2-1 切り替えたか、切り戻したか、その理由：
- 2-1 切り戻しにかかった時間：
- 2-1 Terraform を通さずに切り戻したときの plan と、どちらにそろえたか：
- 2-2 使った AI と、指示（貼り付け）：
- 2-2 ① デプロイの報告と、自分の判断：
- 2-2 ② カナリアの状況の報告と、自分の判断：
- 2-2 ③ 切り替えの報告と、自分の判断：
- 2-2 AI の誤り・ルールに反した動き、自分で行った 2-1 との違い：

## 片付け

- 片付けの状況：済 / 後で行う（予定の時期：　　）
- `terraform destroy` の最後の行：
- state 用のバケットの削除（`delete-state-bucket.sh` の最後の行。バケット名に含まれるアカウント ID は伏せます）：