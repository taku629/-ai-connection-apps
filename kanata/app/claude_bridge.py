import os
import anthropic

client = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY", ""))

CATEGORIES = ["仕事・キャリア", "人間関係", "自己肯定感", "将来への不安", "家族", "恋愛", "その他"]

def match_score_prompt(seeker_worry: str, mentor_worry: str, mentor_resolution: str) -> float:
    """Returns a 0-1 match score between seeker and mentor."""
    resp = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=10,
        messages=[{
            "role": "user",
            "content": (
                f"悩みの相性スコアを0.0〜1.0の数値のみで返してください。\n"
                f"相談者の悩み: {seeker_worry}\n"
                f"メンターが過去に持っていた悩み: {mentor_worry}\n"
                f"メンターがどう乗り越えたか: {mentor_resolution}"
            )
        }]
    )
    try:
        return float(resp.content[0].text.strip())
    except Exception:
        return 0.5

def generate_intro_message(seeker_worry: str, mentor_worry: str, mentor_resolution: str) -> str:
    """Generate an introduction message from AI when a match is made."""
    resp = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=300,
        system="あなたはKanataというメンタリングサービスのAIです。マッチングが成立したことを温かく伝え、会話のきっかけを作ってください。150字以内。",
        messages=[{
            "role": "user",
            "content": (
                f"相談者の悩み: {seeker_worry}\n"
                f"メンターが過去持っていた悩み: {mentor_worry}\n"
                f"マッチング成立の挨拶メッセージを作ってください。"
            )
        }]
    )
    return resp.content[0].text

def ai_suggest_response(conversation_history: list[dict], user_role: str, worry: str) -> str:
    """Suggest a response for the user based on conversation context."""
    history_text = "\n".join([f"{m['role']}: {m['content']}" for m in conversation_history[-6:]])
    resp = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=200,
        system="あなたはKanata AIです。メンタリング会話のサポートをします。返信の提案を1つ、100字以内で。",
        messages=[{
            "role": "user",
            "content": f"悩みのテーマ: {worry}\n会話履歴:\n{history_text}\n\n{'相談者' if user_role == 'seeker' else 'メンター'}として次に言えそうな一言を提案してください。"
        }]
    )
    return resp.content[0].text
