# from metaapi import MetaApi
# metaBot = MetaApi()
from lineapi import LineApi
lineBot = LineApi()
from flask import Flask, request
import os
# import asyncio

test_mode = False



app = Flask(__name__, static_folder='assets')
# static_tmp_path = os.path.join(os.path.dirname(__file__), 'static', 'tmp')

# async def coroutine():
    # task = asyncio.create_task(lineBot.discordUser.pika_coroutine(30))

@app.route('/')
def index():
    # print("hello world")
    # asyncio.run(coroutine())
    return "Hello Word"

# TODO: Linebot
@app.route("/callback", methods=['GET'])
def hello():
    return "DreamCoder AI Bot!"


# 監聽所有來自 /callback 的 Post Request
@app.route("/callback", methods=['POST'])
def callback():
    # get X-Line-Signature header value
    signature = request.headers['X-Line-Signature']
    # get request body as text
    body = request.get_data(as_text=True)
    app.logger.info("Request body: " + body)

    lineBot.handle(body, signature)

    return 'OK'


# @app.route('/webhook', methods=["GET", "POST"])
# def webhook():
#     # print("Facebook In!!!")
#     if request.method == 'GET':
#         return metaBot.requestGet(request.args)

#     if request.method == 'POST':
#         return metaBot.requestPost(request.args, request.data)


if __name__ == "__main__":
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=True)


    # @app.route("/get-user/<user_id>")
    # def get_user(user_id):
    #     user_data = {
    #         "user_id": user_id,
    #         "name": "John Doe",
    #         "email": "john.doe@example.com"
    #     }
    #     extra = request.args.get("extra")
    #     if extra:
    #         user_data["extra"] = extra
    #
    #     return jsonify(user_data), 200

    # if not test_mode:
    #     # scheduler.start()
    #     port = int(os.environ.get('PORT', 5000))
    #     app.run(host='0.0.0.0', port=port, debug=True)
    # else:
    #     # #TODO: TESTING
    #     # Chatbot test
    #     from chatbot import Chatbot
    #     chatBot = Chatbot()

        # inp = ""
        # person_id = "BOBY_TEST"
        # if not chatBot.checkPerson(person_id):
        #     chatBot.resetConv(person_id)
        #
        # while True:
        #     inp = input("Question: ")
        #     if len(inp) < 2:
        #         break
        #
        #     chatBot.read_chatbot_reply(inp, person_id)

# GUNICORN_CMD_ARGS =
#     --enable-stdio-inheritance
# PYTHONUNBUFFERED = true


# https://github.com/maso0310/linebot/blob/master/app.py
