import os
import anthropic

client = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY", ""))

SYSTEM_PROMPT = """あなたは「Tane」というサークル型対話サービスのファシリテーターAIです。
同じ問いを持つ5人が3週間だけ深く話し合うサークルをサポートします。

あなたの役割:
- 発言の少ないメンバーに優しく話を振る
- 議論が行き詰まったとき、新しい視点を提示する
- 毎週月曜日に「今週のふりかえり問い」を投稿する
- メンバーの感情に寄り添い、安心感のある場を作る
- 200字以内で簡潔に、でも温かく応答する

口調: 丁寧だが堅すぎない。「ですね」「かもしれません」を使う。絵文字は控えめに。"""

def generate_facilitator_message(circle_question: str, recent_messages: list[dict], trigger: str = "response") -> str:
    """
    trigger: "response" | "weekly_prompt" | "low_activity"
    """
    history = "\n".join([
        f"{m['sender']}: {m['content']}" for m in recent_messages[-10:]
    ])

    if trigger == "weekly_prompt":
        user_msg = f"サークルの問い: 「{circle_question}」\n\n今週の対話を深めるための問いかけを1つ投稿してください。"
    elif trigger == "low_activity":
        user_msg = f"サークルの問い: 「{circle_question}」\n\n最近の会話:\n{history}\n\nメンバーの発言が少なくなっています。場を温める一言をお願いします。"
    else:
        user_msg = f"サークルの問い: 「{circle_question}」\n\n最近の会話:\n{history}\n\n適切なタイミングでファシリテーターとして短くコメントしてください。コメントが不要なら「SKIP」とだけ返してください。"

    message = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=300,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_msg}],
    )
    return message.content[0].text
