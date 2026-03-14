import os
from pathlib import Path
import anthropic
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / ".env")

SYSTEM_PROMPT = "你是一個專業的AI客服助手。請以友善、準確的態度回答用戶的問題。"
FIRST_MESSAGE = "嗨！請問有什麼我能為您服務的？"
MAX_HISTORY = 20  # 每個用戶最多保留的訊息數


class Chatbot:

    def __init__(self):
        # {person_id: [{"role": "user"/"assistant", "content": "..."}]}
        self.conversations: dict[str, list[dict]] = {}
        self.client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

    def read_chatbot_reply(self, msg: str, person_id: str) -> str:
        try:
            if person_id not in self.conversations:
                self.resetConv(person_id)

            self.conversations[person_id].append({"role": "user", "content": msg})

            response = self.client.messages.create(
                model="claude-haiku-4-5-20251001",
                max_tokens=1024,
                system=SYSTEM_PROMPT,
                messages=self.conversations[person_id],
            )

            reply = response.content[0].text
            self.conversations[person_id].append({"role": "assistant", "content": reply})

            # 限制歷史長度，避免 token 累積過多
            if len(self.conversations[person_id]) > MAX_HISTORY:
                self.conversations[person_id] = self.conversations[person_id][-MAX_HISTORY:]

            return reply

        except Exception as error:
            print("Chatbot error:", error)
            return "不好意思，AI助手暫時無法回應，請稍後再試。"

    def resetConv(self, person_id: str):
        self.conversations[person_id] = [
            {"role": "assistant", "content": FIRST_MESSAGE}
        ]

    def checkPerson(self, person_id: str) -> bool:
        return person_id in self.conversations
