
import json
import re
import urllib.request
import urllib.error
import os
from answer_validator import validate_answer, validate_financial_numbers

OLLAMA_URL = "http" + "://localhost:11434/api/generate"
MODEL_NAME = "qwen3:1.7b"
GEMINI_MODEL = "gemini-3.5-flash-lite"

GEMINI_API_URL = (
    "https://generativelanguage."
    "googleapis.com/v1beta/models/"
    + GEMINI_MODEL
    + ":generateContent"
)


def improve_with_gemini(answer):
    required_headings = [
        "■ 1. 企業の収益力",
        "■ 2. 株価水準",
        "■ 3. 財務健全性",
        "■ 4. 成長性",
        "■ 5. 競争優位性",
        "■ 6. 市場環境",
        "■ 7. 強みとリスク",
        "■ 8. 追加で必要な情報",
        "■ 9. Dr. Knowの総合コメント",
    ]
    api_key = os.environ.get("GEMINI_API_KEY")

    if not api_key:
        return answer

    prompt = f"""
あなたはAI BUFFETTの文章校正担当です。

以下の投資分析レポートを、金融分野に適した自然で正確な日本語に校正してください。

特に次の点を厳守してください。

・日本語として意味が通らない文章は、意味を変えずに修正する。
・「確認済みが高く」など、文法的に不自然な表現を残さない。
・主語と述語の関係を正しくする。
・数値を確認したことと、数値が高い・低いという評価を混同しない。
・比較データがない場合は、優劣を断定しない。
・市場全体の動向と個別企業への影響を混同しない。
・企業名は元の表記を維持する。
・判断できない内容は、無理に文章を補わない。
・「高い」「低い」「優秀」「劣る」などの評価は、元の文章に比較データによる根拠がある場合だけ残す。
・比較データがない数値に対する評価表現は削除し、「比較評価は未実施」とする。
・文章を自然にするために、元の分析にない評価や事実を追加しない。
【修正例】
修正前：「EPSと営業利益率は確認済みが高く」
修正後：「EPSと営業利益率の数値は確認済みですが、比較データがないため、収益力の水準は評価していません。」

【絶対に守るルール】
・金融指標の数値を変更しない。
・企業名や市場データを変更しない。
・新しい事実や数値を追加しない。
・評価や結論を勝手に変更しない。
・未評価の項目を評価済みにしない。
・分析内容を省略しない。
・見出しは必ず自然な日本語にする。
・見出しは次の9項目を指定順で使用する。
■ 1. 企業の収益力、■ 2. 株価水準、■ 3. 財務健全性、■ 4. 成長性、■ 5. 競争優位性、■ 6. 市場環境、■ 7. 強みとリスク、■ 8. 追加で必要な情報、■ 9. Dr. Knowの総合コメント
・見出しと項目の順番を元の文章と完全に一致させる。
・回答本文だけを出力する。

【校正対象】
{answer}
"""

    payload = {
        "contents": [
            {
                "parts": [
                    {"text": prompt}
                ]
            }
        ],
        "generationConfig": {
            "temperature": 0
        }
    }

    request = urllib.request.Request(
        GEMINI_API_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": api_key
        }
    )

    try:
        with urllib.request.urlopen(
            request, timeout=60
        ) as response:
            result = json.loads(
                response.read().decode("utf-8")
            )

        improved_answer = (
            result["candidates"][0]
            ["content"]["parts"][0]["text"].strip()
        )

        if not all(
            heading in improved_answer
            for heading in required_headings
        ):
            return answer

        forbidden_patterns = [
            r"EPS\s*[（(]\s*純利益率",
            r"PER\s*[（(]\s*株価\s*/\s*純利益",
            r"BPS\s*[（(]\s*株価\s*/\s*純資産",
            r"PBR\s*[（(]\s*純資産\s*/\s*株価",
            r"ROE.{0,30}財務健全性",
            r"BPS.{0,30}株価が純資産",
            r"営業利益が純利益の",
        ]

        for pattern in forbidden_patterns:
            if re.search(pattern, improved_answer):
                return answer

        return improved_answer

    except Exception:
        return answer


def analyze_with_dr_know(financial_data, market_context=None):
    market_comments = "\n".join(
        market_context.get("市場環境の表示用コメント", [])
    ) if market_context else "市場環境データなし"
    prompt = f"""
あなたはAI BUFFETTの投資分析アシスタント、Dr. Knowです。
バフェット型の長期企業分析と成長分析を組み合わせてください。

【最重要ルール】
1. 入力データに存在しない数値や事実を作らない。
2. 数値の説明と企業への評価を区別する。
3. 比較データがなければ優劣や高低を評価しない。
4. 情報が不足している項目は「未評価」とする。
5. 指示文やルールを回答に書き写さない。
6. 自然で正確な日本語を使用する。
7. Pythonが計算した金融指標の数値を変更しない。
8. 分析対象データにない業界平均を作らない。

【金融指標の扱い】
・EPSは1株当たり純利益を示す。原則として当期純利益÷期中平均発行済株式数で計算する。
・EPSは株価ではなく利益に関する指標であり、EPSの数値だけで「高値」「低値」「高水準」「低水準」と評価してはいけない。
・EPSは企業間で発行済株式数が異なるため、数値だけで収益力の優劣を判断しない。
・PERは株価÷EPSで計算され、株価が1株当たり利益の何倍かを示す。
・PBRは株価÷BPSで計算され、株価が1株当たり純資産の何倍かを示す。
・PER、PBRだけで割安・割高を判断しない。
・ROEは当期純利益÷自己資本で計算され、自己資本に対する利益の割合を示す。
・ROEを財務健全性の根拠として使わない。
・営業利益率は営業利益÷売上高で計算され、売上高に対する営業利益の割合を示す。
・営業利益率とROEは、回答に表示するとき必ず数値の後ろに「%」を付ける。
・PERとPBRは倍率を示す指標なので「倍」と表示する。
・営業利益率は、同業他社または過去の実績との比較データがない限り、「高水準」「低水準」「優秀」「劣っている」などと評価してはいけない。
・ROEも同業他社または過去の実績との比較データがない限り、優秀、強み、高水準などと評価してはいけない。
・比較データがない場合は「数値確認済み・比較評価未実施」と説明する。
・数値だけを根拠に企業の強みや弱みを断定しない。

【日本語表現のルール】
・「収益力は強調され」など、意味が不自然な表現を使わない。
・「強調される」「注目される」など、根拠のない評価表現を使わない。
・確認できた数値は、数値そのものと確認できる事実を説明する。
・比較できない数値については、評価を保留する。

【回答形式】
以下の9項目を指定順に出力してください。
見出しは変更せず、各項目の内容を簡潔な日本語で説明してください。
前置き、指示文、ルール名は出力しないでください。

■ 1. 企業の収益力
確認できるEPS、営業利益率などの数値と、比較評価の可否を説明する。

■ 2. 株価水準
PER・PBRの数値と意味を説明する。比較データがなければ割安・割高は判断できないと明記する。

■ 3. 財務健全性
財務健全性は、自己資本比率、有利子負債、営業キャッシュフローなどを中心に評価する。自己資本比率が確認できる場合は、総資産に占める自己資本の割合として説明する。有利子負債が確認できる場合は、借入金などの負担を説明する。営業キャッシュフローが確認できる場合は、本業で現金を生み出せているかを確認する。これらの情報が不足している場合は、確認できる項目と未評価の項目を区別する。BPSは1株当たり純資産を示す指標であり、BPSの数値だけで財務健全性を評価してはいけない。自己資本比率、有利子負債、営業キャッシュフローの情報がない場合は「財務健全性は未評価」と明記する。

■ 4. 成長性
売上高、営業利益、純利益の過去の推移を確認する。不足していれば未評価とする。

■ 5. 競争優位性
技術力、ブランド、市場シェア、参入障壁などを確認する。不足していれば未評価とする。

■ 6. 市場環境
{market_comments}
渡された市場環境データを必ず確認する。

次の7指標を、それぞれ独立した項目として記載する。

1. 日経平均
2. TOPIX連動ETF
3. NYダウ
4. NASDAQ
5. ドル円
6. VIX指数
7. 米国10年国債利回り

各指標について、データが存在する場合は数値を必ず記載する。
Pythonから評価コメントが渡されている場合は、そのコメントも記載する。

取得できなかった指標だけを「データ未取得」とする。
取得できた指標を省略してはいけない。
数値や評価コメントを推測で補ってはいけない。
市場データから確認できる傾向と、
個別企業への影響についての推測を区別する。
市場環境データが空の場合は、その旨を明記する。

■ 7. 強みとリスク
強みは、比較データや具体的な根拠によって確認できる事実だけを記載する。EPS・営業利益率・BPSなどの数値が確認できただけでは強みと判断しない。根拠が不足している場合は「確認できる強みは未評価」と記載する。

リスクは、財務上の問題、業績の悪化、事業上の懸念など、入力データで裏付けられる具体的な事実だけを記載する。単に情報が不足していることを企業のリスクとして扱わない。具体的なリスクを確認できない場合は「確認できるリスクは未評価」と記載する。
比較評価できない数値を強みと断定しない。

BPSは「1株当たり純資産」を意味する。
BPSの数値だけで、企業の強みや株価の割安・割高を判断しない。
BPSを「純資産に対する株価の高さ」と説明しない。

EPSは「1株当たり利益」を意味する。
営業利益率は「売上高に対する営業利益の割合」を意味する。
これらの数値は、確認できた数値と指標の意味だけを説明する。
数値の後ろに「収益力の強調」「成長性の強調」などの不自然な評価語を付けない。

強みは、入力データで裏付けられる事実のみを記載する。EPS・営業利益率・BPSなどの数値が確認できただけでは、企業の強みと判断しない。比較データや具体的な根拠がない場合は「確認できる強みは未評価」と記載する。BPSの数値だけで財務健全性や企業の強みを評価しない。

■ 8. 追加で必要な情報
分析精度を高めるために必要な情報を列挙する。

■ 9. Dr. Knowの総合コメント
1〜8の分析結果と矛盾しないように総括する。
6番で取得できた市場指標は、9番でも確認済みとして扱う。
市場環境を未評価と記載するのは、市場環境データが空の場合に限る。
確認できた事実と未評価の項目を明確に区別する。
データ不足の場合は判断を保留する。

【分析対象データ】
{json.dumps({"企業分析データ": financial_data, "市場環境データ": market_context or {}}, ensure_ascii=False, indent=2)}
"""

    payload = {
        "model": MODEL_NAME,
        "system": (
            "あなたは厳密な金融分析アシスタントです。"
            "事実と推測を明確に区別してください。"
            "入力されていない情報は未評価としてください。"
            "存在しない数値や業界平均を作ってはいけません。"
            "自然で正確な日本語で回答してください。"
        ),
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": 0,
            "num_predict": 3000
        }
    }

    data = json.dumps(payload).encode("utf-8")

    request = urllib.request.Request(
        OLLAMA_URL,
        data=data,
        headers={"Content-Type": "application/json"}
    )

    try:
        with urllib.request.urlopen(
            request, timeout=180
        ) as response:

            result = json.loads(
                response.read().decode("utf-8")
            )

        answer = result.get("response", "").strip()
        # 不自然な表現・誤変換を補正
        answer = answer.replace("収益力の強調", "")
        answer = answer.replace("倍率の強調", "")
        answer = answer.replace("収益力強調", "")
        answer = answer.replace("倍率強調", "")
        answer = answer.replace("成長性の強調", "")
        answer = answer.replace("純資産に対する株価の高さ", "1株当たり純資産")
        answer = answer.replace("無価値", "VIX指数")
        answer = answer.replace("风险", "リスク")
        # 中身が空になった括弧を削除
        answer = re.sub(r"[（(]\s*[）)]", "", answer)

        # 金融指標の表示単位を補正
        answer = re.sub(
            r"(営業利益率|ROE)(\s*[:：]?\s*)([0-9][0-9,]*(?:\.[0-9]+)?)(?![0-9.,])(?!\s*%)",
            r"\1\2\3%",
            answer
        )

        answer = re.sub(
            r"(PER|PBR)(\s*[:：]?\s*)([0-9][0-9,]*(?:\.[0-9]+)?)(?![0-9.,])(?!\s*倍)",
            r"\1\2\3倍",
            answer
        )
        # 比較データがない場合のEPS評価を修正
        answer = re.sub(
            r"(EPS\s*[:：]?\s*[0-9][0-9,]*(?:\.[0-9]+)?)\s*[（(]高(?:値|水準)[）)]",
            r"\1（比較評価未実施）",
            answer
        )

        # 比較データがない営業利益率の高評価を修正
        answer = re.sub(
            r"(営業利益率\s*[:：]?\s*[0-9][0-9,]*(?:\.[0-9]+)?\s*%)\s*[（(]高(?:値|水準)[）)]",
            r"\1（比較評価未実施）",
            answer
        )
        # 根拠のない収益力の強みを修正
        answer = answer.replace(
            "収益力の強みが確認可能",
            "収益力の強みは確認できない"
        )
        # 比較データがない営業利益率の高評価を修正
        answer = re.sub(
            r"(営業利益率\s*[:：]?\s*[0-9][0-9,]*(?:\.[0-9]+)?\s*%)\s*[（(]高水準[）)]",
            r"\1（比較評価未実施）",
            answer
        )
        answer = answer.replace(
            "営業利益率は高水準",
            "営業利益率は数値確認済み・比較評価未実施"
        )

        # 根拠のない収益力の強調表現を修正
        answer = answer.replace(
            "収益力が強調され",
            "収益力の比較評価は未実施であり"
        )
        answer = answer.replace(
            "収益力は強調され",
            "収益力の比較評価は未実施であり"
        )
        answer = answer.replace(
            "EPSと営業利益率が高水準",
            "EPSと営業利益率の比較評価は未実施"
        )
        if not answer:
            return "Dr. Knowから有効な回答を取得できませんでした。"
        answer = improve_with_gemini(answer)
        # 金融指標の不自然な説明をPythonで修正
        answer = answer.replace("営業利益の強調", "営業利益率を示しています")
        answer = answer.replace("営業利益率の強調", "営業利益率を示しています")
        answer = answer.replace("財務健全性の強調", "1株当たり純資産を示しています")
        # 総合コメントの根拠のない断定と市場環境の誤説明を修正
        answer = answer.replace("EPSと営業利益率は強力", "EPSと営業利益率の数値は確認済みですが、比較データがないため優劣は評価していません")
        answer = answer.replace("市場環境データも特定のキオクシアのデータが不明", "市場環境は市場全体の指標に基づいて確認しています")
        # 比較データのない数値を「強み」として扱わない
        answer = re.sub(
            r"(?m)^\s*強み\s*[:：].*(?:EPS|営業利益率|BPS).*$",
            "強み: 確認できる強みは未評価（比較データ不足）",
            answer,
        )
        # 分析見出しを正式な名称に統一

        # Pythonで市場環境の7指標を固定表示する
        if market_context:
            market_items = market_context.get("市場環境評価", {})
            market_lines = []

            market_names = [
                "日経平均",
                "TOPIX連動ETF",
                "NYダウ",
                "NASDAQ",
                "ドル円",
                "VIX指数",
                "米国10年国債利回り",
            ]

            for name in market_names:
                item = market_items.get(name)

                if not item:
                    market_lines.append(f"{name}：データ未取得")
                    continue

                change = item.get("前日比率")
                value = item.get("数値")
                status = item.get("評価", "未評価")

                if change is not None:
                    line = f"{name}：前日比 {change:+.3f}%、評価は{status}"
                elif value is not None:
                    unit = "ポイント" if name == "VIX指数" else "%"
                    line = f"{name}：{value}{unit}、評価は{status}"
                else:
                    line = f"{name}：データ未取得"

                market_lines.append(line)

            market_section = (
                "■ 6. 市場環境\n"
                + "\n".join(market_lines)
            )

            answer = re.sub(
                r"(?ms)^\s*■?\s*6[.．].*?(?=^\s*■?\s*7[.．])",
                market_section + "\n\n",
                answer,
            )

            # 総合コメントの市場環境に関する誤った未評価表現を修正
            market_statuses = [
                item.get("評価", "未評価")
                for item in market_items.values()
                if item and item.get("評価") not in (None, "", "未評価")
            ]

            if market_statuses:
                market_summary = (
                    "取得できた市場指標について個別に評価済み。"
                    "市場全体の方向性は、各指標の動向を踏まえて判断する必要がある。"
                )
                answer = re.sub(
                    r"市場環境(?:は|も)?未評価(?:であり|である)?[、，]?|市場環境についても比較データがないため評価していません[。．]?",
                    market_summary,
                    answer
                )

        canonical_headings = {
            1: "■ 1. 企業の収益力",
            2: "■ 2. 株価水準",
            3: "■ 3. 財務健全性",
            4: "■ 4. 成長性",
            5: "■ 5. 競争優位性",
            6: "■ 6. 市場環境",
            7: "■ 7. 強みとリスク",
            8: "■ 8. 追加で必要な情報",
            9: "■ 9. Dr. Knowの総合コメント",
        }

        for number, heading in canonical_headings.items():
            answer = re.sub(
                rf"(?m)^\s*■?\s*{number}\s*[.．].*$",
                heading,
                answer
            )
        validation = validate_answer(answer, financial_data)
        number_validation = validate_financial_numbers(
            answer, financial_data
        )

        if (
            validation.get("重大エラー", False)
            or number_validation.get("重大エラー", False)
        ):
            return (
                "【回答保留】重大な不整合を検出したため、Dr. Knowの回答表示を保留しました。"
                "入力データや分析条件を確認してから再実行してください。"
                "生成された回答本文は表示していません。この結果を売買判断に使用しないでください。"
            )

        all_issues = list(dict.fromkeys(
            validation.get("軽微な警告内容", [])
            + number_validation.get("軽微な警告内容", [])
        ))

        if all_issues:
            answer += "\n\n【回答検証：要確認】"
            answer += f"\n警告件数：{len(all_issues)}件"

            for issue in all_issues:
                answer += f"\n・{issue}"
        else:
            answer += "\n\n【回答検証：警告なし】"

        return answer

    except urllib.error.URLError as error:
        return f"Ollamaとの接続に失敗しました：{error}"

    except TimeoutError:
        return "AIの応答がタイムアウトしました。"

    except Exception as error:
        return f"エラーが発生しました：{error}"
