from flask import Flask, request
from twilio.twiml.messaging_response import MessagingResponse
import anthropic
import os

app = Flask(__name__)

# আপনার API Key এখানে দিন
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "আপনার-anthropic-api-key")

# প্রতিটি ব্যবহারকারীর কথোপকথন সংরক্ষণ
conversation_history = {}

SYSTEM_PROMPT = """তুমি একজন বুদ্ধিমান বাংলা ভাষার WhatsApp সহকারী। 
তুমি সবসময় বাংলায় উত্তর দেবে। 
তুমি বিনয়ী, সহায়ক এবং সংক্ষিপ্ত উত্তর দেবে।
WhatsApp-এ বড় উত্তর না দিয়ে সহজ ভাষায় উত্তর দেবে।"""

@app.route("/webhook", methods=["POST"])
def webhook():
    # WhatsApp থেকে আসা মেসেজ
    incoming_msg = request.values.get("Body", "").strip()
    sender = request.values.get("From", "")

    print(f"মেসেজ পেয়েছি [{sender}]: {incoming_msg}")

    # ব্যবহারকারীর ইতিহাস তৈরি করুন
    if sender not in conversation_history:
        conversation_history[sender] = []

    # নতুন মেসেজ যোগ করুন
    conversation_history[sender].append({
        "role": "user",
        "content": incoming_msg
    })

    # সর্বশেষ ১০টি মেসেজ রাখুন (মেমোরি সীমা)
    if len(conversation_history[sender]) > 20:
        conversation_history[sender] = conversation_history[sender][-20:]

    try:
        # Claude API তে পাঠান
        client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
        response = client.messages.create(
            model="claude-opus-4-5",
            max_tokens=500,
            system=SYSTEM_PROMPT,
            messages=conversation_history[sender]
        )

        reply = response.content[0].text

        # উত্তর ইতিহাসে যোগ করুন
        conversation_history[sender].append({
            "role": "assistant",
            "content": reply
        })

    except Exception as e:
        reply = f"দুঃখিত, একটি সমস্যা হয়েছে। আবার চেষ্টা করুন।\nError: {str(e)}"

    # WhatsApp এ উত্তর পাঠান
    resp = MessagingResponse()
    resp.message(reply)
    return str(resp)

@app.route("/", methods=["GET"])
def home():
    return "✅ WhatsApp AI Agent চলছে!"

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
