import os
import streamlit as st
import pandas as pd
import plotly.graph_objects as go

from datetime import date
from pathlib import Path
from sleep_ai import make_context, render_ai_support

# 診断結果を保存するCSVファイル
DATA_FILE = Path(__file__).with_name("sleep_results.csv")
QUESTIONNAIRE_VERSION = "26問版"
LEGACY_QUESTIONNAIRE_VERSION = "旧版"
# Opt-in only for a single-user local deployment. No public CSV browsing.
LOCAL_HISTORY_ENABLED = os.getenv("SLEEP_ENABLE_LOCAL_HISTORY") == "1"

# ---------------------------------
# 基本設定
# ---------------------------------

def render_highlighted_result(text: str) -> None:
    """診断結果の重要な文言を太字と黄色い下線で強調表示する。"""
    st.markdown(
        f"""
        <div style="
            font-size: 1.4rem;
            font-weight: 700;
            line-height: 1.5;
            text-decoration: underline;
            text-decoration-color: #ffd700;
            text-decoration-thickness: 3px;
            text-underline-offset: 2px;
        ">{text}</div>
        """,
        unsafe_allow_html=True,
    )

st.set_page_config(
    page_title="睡眠セルフチェック",
    page_icon="🌙",
    layout="centered",
)

st.title("🌙 睡眠セルフチェック")
st.caption("AI睡眠サポート付き・開発用ローカルアプリ")
st.write(
    "この1週間の睡眠を振り返り、当てはまるものを選んでください。"
)
st.info(
    "このチェックは、生活習慣を振り返るためのものです。"
    "病気の診断や治療を目的としたものではありません。"
)

# ---------------------------------
# 回答選択肢
# ---------------------------------
# 回答日数が多いほど、気になることの頻度が高い。
score_options = {
    "0日": 0,
    "1〜2日": 1,
    "3〜4日": 2,
    "5〜6日": 3,
    "7日": 4,
}

yes_no_options = ["いいえ", "はい"]

# ---------------------------------
# 設問データ
# ---------------------------------
questions = [
    {
        "id": 1,
        "category": "睡眠時間・リズム",
        "text": "睡眠時間が足りないと感じましたか？",
    },
    {
        "id": 2,
        "category": "睡眠時間・リズム",
        "text": "寝る時刻が、ふだんより2時間以上ずれましたか？",
    },
    {
        "id": 3,
        "category": "睡眠時間・リズム",
        "text": "起きる時刻が、ふだんより2時間以上ずれましたか？",
    },
    {
        "id": 4,
        "category": "睡眠時間・リズム",
        "text": "眠気を感じていても、やることがあって寝るのを後回しにしましたか？",
    },
    {
        "id": 5,
        "category": "寝つき・睡眠の途中",
        "text": "寝ようとしてから、眠りにつくまでに時間がかかりましたか？",
    },
    {
        "id": 6,
        "category": "寝つき・睡眠の途中",
        "text": "眠りについてから、朝起きるまでに何度も目が覚めましたか？",
    },
    {
        "id": 7,
        "category": "寝つき・睡眠の途中",
        "text": "夜中に目が覚めたあと、もう一度眠るまでに時間がかかりましたか？",
    },
    {
        "id": 8,
        "category": "寝つき・睡眠の途中",
        "text": "起きる予定より早く目が覚め、そのあと眠れませんでしたか？",
    },
    {
        "id": 9,
        "category": "朝の休養感",
        "text": "朝起きたとき、眠っても十分に休めた感じがしませんでしたか？",
    },
    {
        "id": 10,
        "category": "朝の休養感",
        "text": "起きてからしばらくたっても、眠気が残っていましたか？",
    },
    {
        "id": 11,
        "category": "日中の過ごしやすさ",
        "text": "日中、起きていたい時間に眠気を感じましたか？",
    },
    {
        "id": 12,
        "category": "日中の過ごしやすさ",
        "text": "日中、眠気で目の前のことに集中しづらいことがありましたか？",
    },
    {
        "id": 13,
        "category": "日中の過ごしやすさ",
        "text": "日中、眠るつもりがないのに、うとうとしたり居眠りをしたりしましたか？",
    },
    {
        "id": 14,
        "category": "日中の過ごしやすさ",
        "text": "眠気や疲れのために、予定していたことを後回しにしましたか？",
    },
    {
        "id": 15,
        "category": "寝る前の習慣・環境",
        "text": "寝る直前まで、スマートフォンなどの画面を見ていましたか？",
    },
    {
        "id": 16,
        "category": "寝る前の習慣・環境",
        "text": "寝る直前に食事や夜食をとりましたか？",
    },
    {
        "id": 17,
        "category": "寝る前の習慣・環境",
        "text": "夕方以降に、コーヒーなどカフェインを含む飲み物を飲みましたか？",
    },
    {
        "id": 18,
        "category": "寝る前の習慣・環境",
        "text": "寝るときに、部屋の明るさが気になりましたか？",
    },
    {
        "id": 19,
        "category": "寝る前の習慣・環境",
        "text": "寝るときに、周りの音が気になりましたか？",
    },
    {
        "id": 20,
        "category": "寝る前の習慣・環境",
        "text": "寝ようとしたとき、考えごとが頭から離れず、気持ちが落ち着きませんでしたか？",
    },
]

warning_questions = [
    {
        "id": 21,
        "text": "寝ている間に呼吸が止まっていたと、人から指摘されたことがありますか？",
    },
    {
        "id": 22,
        "text": "大きないびきがよくあると、人から指摘されたことがありますか？",
    },
    {
        "id": 23,
        "text": "寝ている間に、息が詰まるような感じで目が覚めることが繰り返しありましたか？",
    },
    {
        "id": 24,
        "text": "会話の途中など、起きていたい場面で、眠るつもりがないのに眠り込んだことがありますか？",
    },
    {
        "id": 25,
        "text": "夜、座ったり横になったりしているときに、脚がむずむずするなどの違和感があり、脚を動かしたくなることがありましたか？",
    },
    {
        "id": 26,
        "text": "眠れない日が続き、日中の生活に支障を感じていましたか？",
    },
]

# ---------------------------------
# 集計と結果表示用のメッセージ
# ---------------------------------
def calculate_sleep_scores(answers: dict[int, str]) -> tuple[int, dict[str, int]]:
    """総合点とカテゴリー別スコアを、それぞれ高いほど良い100点満点で返す。"""
    max_item_score = max(score_options.values())
    category_points = {}
    category_max_scores = {}

    for question in questions:
        category = question["category"]
        item_points = max_item_score - score_options[answers[question["id"]]]
        category_points[category] = category_points.get(category, 0) + item_points
        category_max_scores[category] = category_max_scores.get(category, 0) + max_item_score

    total_score = round(sum(category_points.values()) / sum(category_max_scores.values()) * 100)
    category_scores = {
        category: round(points / category_max_scores[category] * 100)
        for category, points in category_points.items()
    }
    return total_score, category_scores


def get_severity(total_score: int) -> tuple[str, str, str]:
    """100点換算した点数から、A～Dの睡眠評価を判定する。"""

    if total_score >= 80:
        return (
            "A",
            "よく眠れている状態",
            "現在の睡眠は、おおむね良好な状態です。"
            "今の生活リズムを大切にしながら、良い習慣を続けていきましょう。",
        )

    if total_score >= 60:
        return (
            "B",
            "睡眠習慣に少し注意が必要",
            "睡眠時間や寝る前の習慣に、少し気になる点があるようです。"
            "起きる時間をそろえる、夕方以降のカフェインを控えるなど、"
            "できることを一つから始めてみましょう。",
        )

    if total_score >= 40:
        return (
            "C",
            "睡眠の見直しが必要",
            "寝つきや夜中の目覚め、日中の眠気など、"
            "いくつかの睡眠の悩みが重なっている可能性があります。"
            "点数が低かった項目を意識して、生活習慣を少しずつ見直してみましょう。",
        )

    return (
        "D",
        "専門家への相談を検討したい状態",
        "睡眠の悩みが、日中の生活にも影響している可能性があります。"
        "症状が長く続いている場合や、生活習慣を見直しても改善しない場合は、"
        "かかりつけ医や睡眠を扱う医療機関への相談を検討しましょう。",
    )

def get_sleep_type(category_scores: dict[str, int]) -> tuple[str, str]:
    """同じ100点満点に換算した分野別スコアから、結果の見出しを選ぶ。"""
    top_category = min(category_scores, key=category_scores.get)
    if category_scores[top_category] == 100:
        return (
            "全体的に整っています",
            "この1週間の回答では、どの分野も100点でした。",
        )

    type_messages = {
        "睡眠時間・リズム": (
            "睡眠時間・リズムに見直しの余地があります",
            "睡眠時間を確保できた日や、寝起きの時刻がずれた日を振り返ってみましょう。",
        ),
        "寝つき・睡眠の途中": (
            "寝つきや途中の目覚めが気になる傾向",
            "寝つき、途中の目覚め、朝早く目が覚めることのうち、"
            "どれが多かったかを振り返ってみましょう。",
        ),
        "朝の休養感": (
            "朝に休めた感じを得にくい傾向",
            "朝すっきりしなかった日について、睡眠時間や前夜の過ごし方を振り返ってみましょう。",
        ),
        "日中の過ごしやすさ": (
            "日中に眠気や疲れが出やすい傾向",
            "日中に眠気や疲れが出やすかった時間帯や場面を振り返ってみましょう。",
        ),
        "寝る前の習慣・環境": (
            "寝る前の習慣や寝室環境に見直しの余地があります",
            "回答で当てはまった項目から、取り組みやすいことを一つ選んでみましょう。",
        ),
    }
    return type_messages[top_category]


def get_sleep_improvement_advice(answers: dict[int, str]) -> list[str]:
    """過去1週間に当てはまった項目に応じて提案する。"""
    advice = []
    frequent_items = {
        question_id
        for question_id, answer in answers.items()
        if score_options[answer] >= score_options["1〜2日"]
    }

    if frequent_items & {1, 4}:
        advice.append(
            "睡眠時間を確保しづらい日は、翌日の起床予定から逆算して、"
            "何時ごろに寝る準備を始めるか考えてみましょう。"
        )

    if frequent_items & {2, 3}:
        advice.append(
            "寝起きの時刻にばらつきがあるときは、"
            "まず起きる時刻をできる範囲でそろえてみましょう。"
        )

    if frequent_items & {5, 20}:
        advice.append(
            "寝る前に考えごとが気になるときは、明日の予定を紙に書き出すなど、"
            "気持ちを落ち着ける時間を作ってみましょう。"
        )

    if frequent_items & {6, 7, 8}:
        advice.append("目が覚めた時刻や、そのあと眠れたかを簡単に記録してみましょう。")

    if frequent_items & {9, 10, 11, 12, 13, 14}:
        advice.append(
            "朝や日中の眠気・疲れが気になった日は、前夜の睡眠時間と、"
            "日中に眠気を感じた時間帯を振り返ってみましょう。"
        )

    if 15 in frequent_items:
        advice.append("寝る前に、スマートフォンなどの画面を見る時間を少し減らしてみましょう。")

    if 16 in frequent_items:
        advice.append("できる日から、食事や夜食をとる時刻と就寝時刻の間に少し時間を空けてみましょう。")

    if 17 in frequent_items:
        advice.append("夕方以降は、カフェインを含まない飲み物に替えてみましょう。")

    if frequent_items & {18, 19}:
        advice.append("寝るときに気になった明るさや音を、調整しやすいところから見直してみましょう。")

    if not advice:
        advice.append("この1週間に続けられた睡眠習慣を振り返り、生活に合うものを続けていきましょう。")

    return advice[:4]


def get_sleep_type_improvement_advice(
    category_scores: dict[str, int],
    answers: dict[int, str],
) -> list[str]:
    """最も整い度が低い睡眠タイプと本人の回答に合わせて提案する。"""
    sleep_type = min(category_scores, key=category_scores.get)
    frequent_items = {
        question_id
        for question_id, answer in answers.items()
        if score_options[answer] >= score_options["1〜2日"]
    }

    advice_by_type = {
        "睡眠時間・リズム": [
            (
                {1, 4},
                "睡眠時間が足りなかった日や寝るのを後回しにした日があるため、"
                "翌日の起床時刻から逆算して、寝る準備を始める時刻を決めてみましょう。",
            ),
            (
                {2, 3},
                "寝る時刻や起きる時刻がずれた日があるため、まずは毎日の起床時刻を"
                "できる範囲でそろえてみましょう。",
            ),
        ],
        "寝つき・睡眠の途中": [
            (
                {5, 20},
                "寝つきにくさや考えごとが気になるため、就寝前に明日の予定を書き出し、"
                "落ち着いて過ごす時間を作ってみましょう。",
            ),
            (
                {6, 7, 8},
                "夜中や早朝に目が覚めた日があるため、目が覚めた時刻とその後の様子を"
                "簡単に記録してみましょう。",
            ),
        ],
        "朝の休養感": [
            (
                {9, 10},
                "朝の休養感や起床後の眠気が気になるため、睡眠時間と起床時の調子を"
                "一緒に記録し、休めた日の過ごし方を振り返ってみましょう。",
            ),
        ],
        "日中の過ごしやすさ": [
            (
                {11, 12, 13, 14},
                "日中に眠気や疲れが出た時間・場面を、前夜の睡眠時間とあわせて記録し、"
                "どんなときに強くなるか確かめてみましょう。",
            ),
        ],
        "寝る前の習慣・環境": [
            (
                {15},
                "寝る直前まで画面を見ていた日があるため、就寝前は画面を見る時間を"
                "少し減らし、別のリラックス方法を試してみましょう。",
            ),
            (
                {16},
                "寝る直前に食事をした日があるため、できる日から食事と就寝の間に"
                "少し時間を空けてみましょう。",
            ),
            (
                {17},
                "夕方以降にカフェインをとった日があるため、夕方以降はカフェインを"
                "含まない飲み物に替えてみましょう。",
            ),
            (
                {18, 19},
                "寝室の明るさや音が気になったため、照明を落とす・耳栓を使うなど、"
                "調整しやすい環境から見直してみましょう。",
            ),
            (
                {20},
                "考えごとで落ち着かないことがあるため、寝る前に明日の予定を書き出し、"
                "気持ちを切り替える時間を作ってみましょう。",
            ),
        ],
    }

    advice = [
        message
        for question_ids, message in advice_by_type[sleep_type]
        if frequent_items & question_ids
    ]
    if not advice:
        advice.append(
            "睡眠の時刻や気になった症状を記録し、調子のよい日との違いを"
            "振り返ってみましょう。"
        )

    return advice[:2]


def save_sleep_result(
    name: str,
    age: int,
    sleeping_time: float,
    answer_date,
    total_score: int,
    severity_grade: str,
    severity_title: str,
    sleep_type_title: str,
    warning_count: int,
) -> None:
    """今回の診断結果をCSVへ保存する。"""

    new_result = pd.DataFrame(
        [
            {
                "氏名": name.strip(),
                "年齢": int(age),
                "睡眠時間": float(sleeping_time),
                "回答日": answer_date.isoformat(),
                "睡眠スコア": total_score,
                "評価": severity_grade,
                "睡眠状態": severity_title,
                "睡眠タイプ": sleep_type_title,
                "注意項目数": warning_count,
                "設問版": QUESTIONNAIRE_VERSION,
            }
        ]
    )

    if DATA_FILE.exists():
        saved_results = pd.read_csv(
            DATA_FILE,
            encoding="utf-8-sig",
        )
        if "設問版" in saved_results:
            saved_results["設問版"] = saved_results["設問版"].fillna(LEGACY_QUESTIONNAIRE_VERSION)
        else:
            saved_results["設問版"] = LEGACY_QUESTIONNAIRE_VERSION

        saved_results = pd.concat(
            [saved_results, new_result],
            ignore_index=True,
        )
    else:
        saved_results = new_result

    saved_results.to_csv(
        DATA_FILE,
        index=False,
        encoding="utf-8-sig",
    )


def load_person_history(name: str) -> pd.DataFrame:
    """同じ氏名で保存された過去の結果を読み込む。"""

    if not DATA_FILE.exists():
        return pd.DataFrame()

    saved_results = pd.read_csv(
        DATA_FILE,
        encoding="utf-8-sig",
    )

    person_history = saved_results[
        saved_results["氏名"].astype(str).str.strip()
        == name.strip()
    ].copy()

    if person_history.empty:
        return person_history

    person_history["回答日"] = pd.to_datetime(
        person_history["回答日"],
        errors="coerce",
    )

    person_history = person_history.dropna(
        subset=["回答日"]
    )

    return person_history.sort_values("回答日", kind="stable")

def create_sleep_radar_chart(category_scores: dict[str, int]):
    """集計済みのカテゴリー別スコアをレーダーチャートに表示する。"""
    categories = list(category_scores)
    good_percentages = list(category_scores.values())

    # 最後に最初の項目をもう一度入れて、線を閉じる
    chart_categories = categories + [categories[0]]
    chart_values = good_percentages + [good_percentages[0]]

    fig = go.Figure()

    fig.add_trace(
        go.Scatterpolar(
            r=chart_values,
            theta=chart_categories,
            fill="toself",
            mode="lines+markers",
            name="睡眠の整い度",
            hovertemplate="%{theta}：%{r}点<extra></extra>",
        )
    )

    fig.update_layout(
        polar={
            "radialaxis": {
                "visible": True,
                "range": [0, 100],
                "tickvals": [0, 20, 40, 60, 80, 100],
            }
        },
        showlegend=False,
        height=480,
        margin={
            "l": 60,
            "r": 60,
            "t": 40,
            "b": 40,
        },
    )

    return fig, categories, good_percentages

# ---------------------------------
# 入力フォーム
# ---------------------------------
with st.form("sleep_check_form"):
    st.subheader("回答者情報")

    save_locally = st.checkbox("この端末に結果を保存する（自分専用の場合のみ）", value=False, disabled=not LOCAL_HISTORY_ENABLED) and LOCAL_HISTORY_ENABLED
    name = st.text_input(
        "氏名（保存しない場合は空欄で可）",
        placeholder="例：山田 花子",
        disabled=not LOCAL_HISTORY_ENABLED,
    )

    age = st.number_input(
        "年齢",
        min_value=0,
        max_value=120,
        value=60,
        step=1,
    )

    sleeping_time = st.number_input(
        "平均的な睡眠時間（時間）",
        min_value=0.0,
        max_value=24.0,
        value=7.0,
        step=0.5,
        help="この1週間の平均的な睡眠時間を入力してください。",
    )

    answer_date = st.date_input(
        "アンケート回答日",
        value=date.today(),
        disabled=True,
        help="回答日は自動で本日の日付に設定され、変更できません。",
    )

    st.caption(
        "保存を選択したときだけ、このアプリと同じフォルダーのCSVに記録します。共有サーバーでは使用しないでください。"
        if LOCAL_HISTORY_ENABLED else "個人情報保護のため記録保存は初期設定で無効です（自分専用ローカル環境でのみ有効化できます）。"
    )

    st.subheader("今いちばん困っていること")

    main_sleep_problem = st.radio(
        "今、睡眠でいちばん困っていることは何ですか？",
        options=[
            "なかなか寝つけない",
            "夜中に何度も目が覚める",
            "朝早く目が覚めてしまう",
            "寝ても疲れが取れない",
            "日中に眠くなる",
            "特に困っていないが、睡眠の質をさらに高めたい",
        ],
        key="main_sleep_problem",
    )

    st.divider()

    st.subheader("1．ふだんの睡眠について")
    st.caption("この1週間を振り返り、次のことが何日あったかお答えください。")

    answers = {}

    current_category = None
    for question in questions:
        if question["category"] != current_category:
            current_category = question["category"]
            st.markdown(f"**{current_category}**")

        answers[question["id"]] = st.radio(
            f"Q{question['id']}．{question['text']}",
            options=list(score_options),
            index=None,
            horizontal=True,
            key=f"q_{question['id']}",
        )

    st.divider()
    st.subheader("2．睡眠で気になるサイン")
    st.caption(
        "ここ最近のことを振り返り、「はい」か「いいえ」でお答えください。"
        "ここでの回答は総合点に影響しません。"
    )

    warning_answers = {}

    for question in warning_questions:
        warning_answers[question["id"]] = st.radio(
            f"Q{question['id']}．{question['text']}",
            options=yes_no_options,
            index=None,
            horizontal=True,
            key=f"warning_{question['id']}",
        )

    st.divider()

    submitted = st.form_submit_button(
        "セルフチェック結果を表示",
        type="primary",
        use_container_width=True,
    )

# ---------------------------------
# 結果表示
# ---------------------------------
if submitted:
    # 新しい提出では以前の結果やAIプランを消す。
    st.session_state.pop("completed_check", None)
    st.session_state.pop("ai_plan", None)
    st.session_state.pop("ai_plan_source", None)
    # 氏名の簡易バリデーション
    # - 入力が文字列であること
    # - 空白だけでないこと
    # - 少なくとも1文字以上の文字（数字以外の文字）が含まれていること
    cleaned_name = name if isinstance(name, str) else ""
    if save_locally and (not cleaned_name.strip() or not any(
        ch.isalpha() for ch in cleaned_name.replace(" ", "")
    )):
        st.error(
            "氏名を正しく入力してください（例：山田 花子）。\n"
            "名前には文字が含まれている必要があります。"
        )
        st.stop()
    # 年齢の追加検証（念のため）
    try:
        age_val = int(age)
    except Exception:
        st.error("年齢は数値で入力してください。")
        st.stop()

    if not (0 <= age_val <= 120):
        st.error("年齢は0〜120の範囲で入力してください。")
        st.stop()

    # 回答日に過去日が選択されている場合はエラー表示
    if answer_date < date.today():
        st.error("アンケート回答日に過去日が選択されています。回答日は今日以降の日付を指定してください。")
        st.stop()


    unanswered = [
        f"Q{question_id}"
        for question_id, answer in {**answers, **warning_answers}.items()
        if answer is None
    ]
    if unanswered:
        st.error(f"未回答の項目にお答えください（{'、'.join(unanswered)}）。")
        st.stop()

    total_score, category_scores = calculate_sleep_scores(answers)

    severity_grade, severity_title, severity_message = get_severity(
        total_score
    )

    sleep_type_title, sleep_type_message = get_sleep_type(
        category_scores
    )

    positive_warnings = [
        question
        for question in warning_questions
        if warning_answers[question["id"]] == "はい"
    ]

    warning_count = len(positive_warnings)

    if save_locally:
        save_sleep_result(
            name=name,
            age=age,
            sleeping_time=sleeping_time,
            answer_date=answer_date,
            total_score=total_score,
            severity_grade=severity_grade,
            severity_title=severity_title,
            sleep_type_title=sleep_type_title,
            warning_count=warning_count,
        )

        st.success("今回の結果をこの端末に保存しました。")
    st.session_state["completed_check"] = {
        "name": name if save_locally else "", "saved": save_locally,
        "age": age_val, "sleeping_time": sleeping_time,
        "main_sleep_problem": main_sleep_problem,
        "answers": answers.copy(), "warning_answers": warning_answers.copy(),
        "total_score": total_score, "category_scores": category_scores.copy(),
        "severity_grade": severity_grade, "severity_title": severity_title,
        "severity_message": severity_message, "sleep_type_title": sleep_type_title,
        "sleep_type_message": sleep_type_message, "positive_warnings": positive_warnings,
    }
    st.session_state["check_revision"] = st.session_state.get("check_revision", 0) + 1

# Streamlit reruns when any AI control changes. Keep submitted results visible
# without recalculating or writing another CSV row.
if "completed_check" in st.session_state:
    result = st.session_state["completed_check"]
    name = result["name"]
    age_val = result["age"]
    sleeping_time = result["sleeping_time"]
    main_sleep_problem = result["main_sleep_problem"]
    answers = result["answers"]
    warning_answers = result["warning_answers"]
    total_score = result["total_score"]
    category_scores = result["category_scores"]
    severity_grade = result["severity_grade"]
    severity_title = result["severity_title"]
    severity_message = result["severity_message"]
    sleep_type_title = result["sleep_type_title"]
    sleep_type_message = result["sleep_type_message"]
    positive_warnings = result["positive_warnings"]
    st.caption("最後に提出したセルフチェックの結果です。フォームを更新した場合は再提出してください。")
    st.divider()
    st.header("あなたの診断結果")

    st.metric(
        label="睡眠セルフチェック合計点",
        value=f"{total_score}点",
        delta="100点満点",
        delta_color="off",
    )

    st.progress(total_score / 100)

    render_highlighted_result(f"総合評価：{severity_grade}評価")

    render_highlighted_result(severity_title)
    st.write(severity_message)

    render_highlighted_result(f"主な睡眠タイプ：{sleep_type_title}")
    st.write(sleep_type_message)
    render_highlighted_result(f"最も気になっている悩み：{main_sleep_problem}")

    with st.expander(
        "睡眠の悩み別の結果を見る",
        expanded=True,
    ):
        st.caption(
            "総合点は高いほど良い状態です。"
            "このレーダーチャートも、外側に広がるほど"
            "その分野の状態が良いことを示します。"
        )

        radar_chart, radar_categories, good_percentages = (
            create_sleep_radar_chart(category_scores)
        )

        st.plotly_chart(
            radar_chart,
            use_container_width=True,
            key="sleep_radar_chart",
        )

        st.write("#### 睡眠の整い度")

        for category, percentage in zip(
            radar_categories,
            good_percentages,
        ):
            render_highlighted_result(
                f"{category}：{percentage}点"
            )

    st.subheader("睡眠で気になるサイン")
    if positive_warnings:
        st.warning(
            "「はい」と答えた項目が気になる場合は、医療機関への相談をご検討ください。"
        )
        for question in positive_warnings:
            st.write(f"・Q{question['id']}：{question['text']}")

        if warning_answers[21] == "はい" or warning_answers[24] == "はい":
            st.info(
                "睡眠中に呼吸が止まると指摘された場合や、強い眠気で日常生活に"
                "支障がある場合は、総合点にかかわらず医療機関にご相談ください。"
            )
    else:
        st.write("今回は「はい」と答えた項目はありませんでした。")

    # 睡眠改善の提案
    if total_score < 70:
        st.subheader("睡眠タイプ別の個別改善策")
        st.write(
            f"回答内容から「{sleep_type_title}」に合わせた提案です。"
            "すべてを一度に変えず、取り組みやすいものから試してみましょう。"
        )
        sleep_advice = get_sleep_type_improvement_advice(category_scores, answers)
    else:
        st.subheader("眠りの質を上げるための提案")
        st.write(
            "すべてを一度に変える必要はありません。"
            "続けやすいものを一つ選んで試してみましょう。"
        )
        sleep_advice = get_sleep_improvement_advice(answers)

    for number, advice in enumerate(sleep_advice, start=1):
        render_highlighted_result(f"{number}．{advice}")

    st.divider()
    st.caption(
        "この結果は医療上の診断ではありません。"
        "強い日中の眠気、呼吸停止、大きないびき、長く続く不眠、"
        "生活への大きな支障がある場合は、医療機関へご相談ください。"
    )

    # New AI feature (the context intentionally contains no name or dates).
    ai_context = make_context(
        age_val, sleeping_time, total_score, category_scores,
        main_sleep_problem, answers, warning_answers, questions,
    )
    render_ai_support(ai_context, st.session_state["check_revision"])

    st.divider()
    st.header("過去の結果との比較")

    history = load_person_history(name) if result["saved"] else pd.DataFrame()

    if history.empty:
        st.info("過去の診断結果はありません。" if result["saved"] else "ローカル保存を選択していないため、過去の記録は表示しません。")

    else:
        st.write(
            f"{name}さんの診断結果を表示しています。"
        )

        comparable_history = history[history["設問版"] == QUESTIONNAIRE_VERSION]
        if len(comparable_history) < len(history):
            st.caption("旧版の結果も記録一覧に表示します。点数の比較とグラフは同じ26問版の記録が対象です。")

        if len(comparable_history) >= 2:
            latest_score = int(comparable_history.iloc[-1]["睡眠スコア"])
            previous_score = int(comparable_history.iloc[-2]["睡眠スコア"])

            score_difference = (
                latest_score - previous_score
            )

            if score_difference > 0:
                st.success(
                    f"前回より{score_difference}点上がりました。"
                )

            elif score_difference < 0:
                st.warning(
                    f"前回より{abs(score_difference)}点下がりました。"
                )

            else:
                st.info(
                    "前回と同じ点数です。"
                )

        elif len(comparable_history) == 1:
            st.info("この設問での初回の記録です。次回から点数を比較できます。")

        chart_data = comparable_history[
            ["回答日", "睡眠スコア"]
        ].copy()

        chart_data = chart_data.set_index(
            "回答日"
        )

        st.subheader("睡眠スコアの変化")
        st.line_chart(chart_data)

        display_history = history[
            [
                "回答日",
                "年齢",
                "睡眠時間",
                "睡眠スコア",
                "評価",
                "睡眠状態",
                "睡眠タイプ",
                "注意項目数",
                "設問版",
            ]
        ].copy()

        display_history["回答日"] = (
            display_history["回答日"]
            .dt.strftime("%Y年%m月%d日")
        )

        st.subheader("これまでの記録")

        st.dataframe(
            display_history,
            hide_index=True,
            use_container_width=True,
        )

        csv_data = display_history.to_csv(
            index=False
        ).encode("utf-8-sig")

        st.download_button(
            label="自分の記録をCSVで保存",
            data=csv_data,
            file_name=f"{name}_睡眠診断記録.csv",
            mime="text/csv",
        )
