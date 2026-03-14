import os
from pathlib import Path
from dotenv import load_dotenv
load_dotenv(Path(__file__).parent.parent / ".env")

from chatbot import Chatbot
from google import genai
from pathlib import Path

from flask import abort
from linebot.v3.messaging import (
    Configuration,
    ApiClient,
    MessagingApi,
    AsyncMessagingApi,
    MessagingApiBlob,
    ReplyMessageRequest,
    PushMessageRequest,
    TextMessage,
    TemplateMessage,
    FlexMessage,
    QuickReply,
    QuickReplyItem,
    ConfirmTemplate,
    ButtonsTemplate,
    CarouselTemplate,
    CarouselColumn,
    ImageCarouselTemplate,
    ImageCarouselColumn,
    FlexCarousel,
    FlexBubble,
    FlexImage,
    FlexBox,
    FlexText,
    FlexIcon,
    FlexButton,
    FlexSeparator,
    MessageAction,
    RichMenuRequest,
    RichMenuArea,
    RichMenuSize,
    RichMenuBounds,
    RichMenuSwitchAction,
    CreateRichMenuAliasRequest,
    URIAction,
    PostbackAction,
    DatetimePickerAction,
    CameraAction,
    CameraRollAction,
    LocationAction,
    ShowLoadingAnimationRequest
)
from linebot.v3.webhooks import (
    MessageEvent,
    TextMessageContent,
    ImageMessageContent,
    PostbackEvent,
)
from linebot.v3 import WebhookHandler
from linebot.v3.exceptions import InvalidSignatureError

chatBot = Chatbot()

linebot_token = os.getenv("LINE_CHANNEL_ACCESS_TOKEN")
linebot_channel_secret = os.getenv("LINE_CHANNEL_SECRET")
configuration = Configuration(access_token=linebot_token)
handler = WebhookHandler(linebot_channel_secret)

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
client = genai.Client(api_key=GOOGLE_API_KEY)
google_model = "gemini-2.0-flash"

assets_dir = Path("assets")
assets_dir.mkdir(exist_ok=True)
assetUrl = "https://dreamcoder.zeabur.app/assets/"

image_A_path = './resource/menu_a.jpg'
image_B_path = './resource/menu_b.jpg'

general_quick_reply = QuickReply(items=[
    QuickReplyItem(action=MessageAction(label="AI機器人有什麼功用", text="AI機器人有什麼功用？")),
    QuickReplyItem(action=MessageAction(label="加入AI社群", text="加入AI社群")),
    QuickReplyItem(action=MessageAction(label="技術顧問諮詢", text="預約30分鐘顧問諮詢")),
])


def rich_menu_object_a_json():
    return {
        "size": {"width": 2500, "height": 1686},
        "selected": True,
        "name": "功能選單A-點擊價目表切換",
        "chatBarText": "點擊打開選單",
        "areas": [
            {"bounds": {"x": 9,    "y": 3,   "width": 824, "height": 838}, "action": {"type": "message", "text": "查看樣板1"}},
            {"bounds": {"x": 845,  "y": 4,   "width": 805, "height": 833}, "action": {"type": "message", "text": "查看樣板2"}},
            {"bounds": {"x": 4,    "y": 850, "width": 833, "height": 833}, "action": {"type": "uri", "uri": "https://line.me/R/nv/recommendOA/%40818vodvp"}},
            {"bounds": {"x": 841,  "y": 846, "width": 805, "height": 837}, "action": {"type": "richmenuswitch", "richMenuAliasId": "richmenu-alias-b", "data": "richmenu-changed-to-b"}},
            {"bounds": {"x": 1663, "y": 0,   "width": 833, "height": 1683}, "action": {"type": "message", "text": "EDM介紹"}},
        ]
    }


def rich_menu_object_b_json():
    return {
        "size": {"width": 2500, "height": 1686},
        "selected": True,
        "name": "功能選單B-點擊IG格切換",
        "chatBarText": "點擊打開選單",
        "areas": [
            {"bounds": {"x": 91,   "y": 103, "width": 705, "height": 681}, "action": {"type": "message", "text": "建議訊息"}},
            {"bounds": {"x": 891,  "y": 103, "width": 710, "height": 685}, "action": {"type": "postback", "text": "這格可以設定進階互動功能，記得可以輸入「查看樣版1、查看樣版2」查看訊息模板", "data": "action=選單B"}},
            {"bounds": {"x": 87,   "y": 879, "width": 713, "height": 722}, "action": {"type": "uri", "uri": "https://dreamcoder.online/chatgpt-ai-bot/"}},
            {"bounds": {"x": 887,  "y": 883, "width": 718, "height": 709}, "action": {"type": "richmenuswitch", "richMenuAliasId": "richmenu-alias-a", "data": "richmenu-changed-to-a"}},
            {"bounds": {"x": 1691, "y": 87,  "width": 722, "height": 1505}, "action": {"type": "uri", "uri": "https://qlieer.com"}},
        ]
    }


def create_action(action):
    t = action['type']
    if t == 'uri':
        return URIAction(uri=action.get('uri'))
    elif t == 'message':
        return MessageAction(text=action.get('text'))
    elif t == 'postback':
        return PostbackAction(text=action.get('text'), data=action.get('data'))
    elif t == 'datetimepicker':
        return DatetimePickerAction(data=action.get('data'), mode=action.get('mode'))
    else:
        return RichMenuSwitchAction(rich_menu_alias_id=action.get('richMenuAliasId'), data=action.get('data'))


@handler.add(MessageEvent, message=ImageMessageContent)
def handle_image(event):
    pass


@handler.add(MessageEvent, message=TextMessageContent)
def handle_text(event):
    msg = event.message.text
    person_id = f"line_{event.source.user_id}"

    with ApiClient(configuration) as api_client:
        api_instance = AsyncMessagingApi(api_client)
        line_bot_api = MessagingApi(api_client)
        loading = ShowLoadingAnimationRequest(chatId=event.source.user_id, loadingSeconds=30)

        # ── 系統指令 ──────────────────────────────────────────────
        if msg.startswith("/clear"):
            chatBot.resetConv(person_id)
            line_bot_api.reply_message(ReplyMessageRequest(
                reply_token=event.reply_token,
                messages=[TextMessage(text="好的，讓我們開啟新的對話。", quick_reply=general_quick_reply)]
            ))

        elif msg.startswith("/指令"):
            content = (
                "【AI機器人指令】\n"
                "/clear：清除對話記憶，重新開始\n"
                "/cuid：查看你的 LINE User ID\n\n"
                "💬 直接輸入任何問題，AI 會從知識庫中搜尋並回答。\n\n"
                "🛠 管理員指令：\n"
                "crm：建立 Rich Menu\n"
                "drm：刪除 Rich Menu"
            )
            line_bot_api.reply_message(ReplyMessageRequest(
                reply_token=event.reply_token,
                messages=[TextMessage(text=content, quick_reply=general_quick_reply)]
            ))

        elif msg.startswith("/dm"):
            msgList = msg.split()
            line_bot_api.push_message(PushMessageRequest(
                to=msgList[1],
                messages=[TextMessage(text=msgList[2])]
            ))

        elif msg.startswith("/cuid"):
            line_bot_api.reply_message(ReplyMessageRequest(
                reply_token=event.reply_token,
                messages=[TextMessage(text=f"🔥 LINE User ID: {event.source.user_id}")]
            ))

        # ── 樣板展示 ──────────────────────────────────────────────
        elif msg == "建議訊息":
            textMsg = TextMessage(
                text="下方查看6種建議訊息型態。",
                quick_reply=QuickReply(items=[
                    QuickReplyItem(action=MessageAction(label="訊息一", text="一般訊息")),
                    QuickReplyItem(action=PostbackAction(label="訊息二", data="action=建議訊息&itemid=1")),
                    QuickReplyItem(action=DatetimePickerAction(label="選擇日期", data="datetime_postback", mode="datetime")),
                    QuickReplyItem(action=CameraAction(label="照相機")),
                    QuickReplyItem(action=CameraRollAction(label="圖庫")),
                    QuickReplyItem(action=LocationAction(label="傳送位址")),
                ])
            )
            line_bot_api.reply_message(ReplyMessageRequest(reply_token=event.reply_token, messages=[textMsg]))

        elif msg == "預約30分鐘顧問諮詢":
            line_bot_api.reply_message(ReplyMessageRequest(
                reply_token=event.reply_token,
                messages=[TextMessage(text="👉 顧問預約連結：https://tidycal.com/dreamcoder", quick_reply=general_quick_reply)]
            ))

        elif msg == "查看樣板1":
            api_instance.show_loading_animation(loading)
            tmpl = TemplateMessage(
                alt_text='查看樣板',
                template=ButtonsTemplate(
                    title='官方Line機器人 - 樣板介紹',
                    text='樣板分為以下四種類：',
                    thumbnail_image_url=assetUrl + "chatbot.jpg",
                    image_aspect_ratio="square",
                    actions=[
                        MessageAction(label='按鈕樣板', text='按鈕樣板'),
                        MessageAction(label='確認樣板', text='確認樣板'),
                        MessageAction(label='輪播樣板', text='輪播樣板'),
                        MessageAction(label='圖片輪播樣板', text='圖片輪播樣板'),
                    ]
                ),
                quick_reply=general_quick_reply
            )
            line_bot_api.reply_message(ReplyMessageRequest(reply_token=event.reply_token, messages=[tmpl]))

        elif msg == "查看樣板2":
            api_instance.show_loading_animation(loading)
            tmpl = TemplateMessage(
                alt_text='查看樣板',
                template=ButtonsTemplate(
                    title='官方Line機器人 - 樣板介紹',
                    text='高級樣板分為以下四種類：',
                    thumbnail_image_url=assetUrl + "chatbot.jpg",
                    image_aspect_ratio="square",
                    actions=[
                        MessageAction(label='商店資訊', text='商店資訊'),
                        MessageAction(label='商品資訊', text='商品資訊'),
                        MessageAction(label='QR掃碼', text='QR掃碼'),
                        MessageAction(label='商品輪播', text='商品輪播'),
                    ]
                ),
                quick_reply=general_quick_reply
            )
            line_bot_api.reply_message(ReplyMessageRequest(reply_token=event.reply_token, messages=[tmpl]))

        elif msg == "按鈕樣板":
            api_instance.show_loading_animation(loading)
            tmpl = TemplateMessage(
                alt_text='按鈕樣板',
                template=ButtonsTemplate(
                    title='按鈕樣板',
                    text='按鈕可以傳送文字或是連結',
                    thumbnail_image_url=assetUrl + "chatbot.jpg",
                    image_aspect_ratio="square",
                    actions=[
                        PostbackAction(label='文字訊息', text='哈囉你好嗎', data='action=按鈕樣板&itemid=1'),
                        URIAction(label='ChatGPT AI 客服機器人', uri='https://dreamcoder.online/chatgpt-ai-bot/'),
                    ]
                ),
                quick_reply=general_quick_reply
            )
            line_bot_api.reply_message(ReplyMessageRequest(reply_token=event.reply_token, messages=[tmpl]))

        elif msg == "輪播樣板":
            api_instance.show_loading_animation(loading)
            tmpl = TemplateMessage(
                alt_text='輪播樣板',
                template=CarouselTemplate(columns=[
                    CarouselColumn(
                        thumbnail_image_url=assetUrl + "chatgpt-sb.jpg",
                        title='ChatGPT 葵花寶典｜行銷秘笈',
                        text='提供了超過1200個指令模板，八大社群工具、創意靈感激發、文案內容優化、豐富行銷策略等等，讓您省時又省力！',
                        actions=[
                            PostbackAction(label='我要購買', text='購買葵花寶典', data='action=輪播樣板&itemid=1'),
                            URIAction(label='網站連結', uri='https://dreamcoder.online/chatgpt-secret-book/'),
                        ]
                    ),
                    CarouselColumn(
                        thumbnail_image_url=assetUrl + "mj-sb.jpg",
                        title='Midjourney太玄經｜快速產圖秘笈',
                        text='包含400+個Midjourney咒語模板，1500+張成品範例圖。',
                        actions=[
                            PostbackAction(label='我要購買', text='購買太玄經', data='action=輪播樣板&itemid=2'),
                            URIAction(label='網站連結', uri='https://dreamcoder.online/midjourney-secret-book/'),
                        ]
                    ),
                    CarouselColumn(
                        thumbnail_image_url=assetUrl + "chatgpt-business-sb.jpg",
                        title='ChatGPT 北冥神功｜經商成功秘笈',
                        text='提供超過1000個指令模板，涵蓋品牌建立、領導、團隊溝通、運營、財務、技術、行銷、產品研發、招聘、客戶服務、法律等領域。',
                        actions=[
                            PostbackAction(label='我要購買', text='購買北冥神功', data='action=輪播樣板&itemid=3'),
                            URIAction(label='網站連結', uri='https://dreamcoder.online/chatgpt-secret-business-book/'),
                        ]
                    ),
                ]),
                quick_reply=general_quick_reply
            )
            line_bot_api.reply_message(ReplyMessageRequest(reply_token=event.reply_token, messages=[tmpl]))

        elif msg == "確認樣板":
            api_instance.show_loading_animation(loading)
            tmpl = TemplateMessage(
                alt_text='確認樣板',
                template=ConfirmTemplate(
                    title='確認樣板',
                    text='確認樣板可以設定兩種按鈕選擇',
                    actions=[
                        PostbackAction(label='Yes', text='Yes', data='action=確認樣板&itemid=1'),
                        MessageAction(label='No', text='No'),
                    ]
                ),
                quick_reply=general_quick_reply
            )
            line_bot_api.reply_message(ReplyMessageRequest(reply_token=event.reply_token, messages=[tmpl]))

        elif msg == "圖片輪播樣板":
            api_instance.show_loading_animation(loading)
            tmpl = TemplateMessage(
                alt_text='圖片輪播樣板',
                template=ImageCarouselTemplate(columns=[
                    ImageCarouselColumn(image_url=assetUrl + "chatbot.jpg", action=PostbackAction(label='點此查看', text='圖片輪播樣板\n圖片一回覆', data='action=圖片輪播樣板&itemid=1')),
                    ImageCarouselColumn(image_url=assetUrl + "chatbot.jpg", action=PostbackAction(label='一排最多10個', text='圖片輪播樣板\n圖片二回覆', data='action=圖片輪播樣板&itemid=2')),
                    ImageCarouselColumn(image_url=assetUrl + "chatbot.jpg", action=PostbackAction(text='圖片輪播樣板\n圖片三回覆', data='action=圖片輪播樣板&itemid=3')),
                    ImageCarouselColumn(image_url=assetUrl + "chatbot.jpg", action=PostbackAction(text='圖片輪播樣板\n圖片四回覆', data='action=圖片輪播樣板&itemid=4')),
                ]),
                quick_reply=general_quick_reply
            )
            line_bot_api.reply_message(ReplyMessageRequest(reply_token=event.reply_token, messages=[tmpl]))

        # ── Flex 展示 ─────────────────────────────────────────────
        elif msg == '商店資訊':
            api_instance.show_loading_animation(loading)
            bubble = FlexBubble(
                direction='ltr',
                hero=FlexImage(url=assetUrl + "dreamcoder.jpg", size='full', aspect_ratio='3:2', aspect_mode='cover', action=URIAction(uri='https://dreamcoder.online/chatgpt-ai-bot/', label='label')),
                body=FlexBox(layout='vertical', contents=[
                    FlexText(text='DreamCoder 編夢者', weight='bold', size='xl'),
                    FlexBox(layout='baseline', margin='md', contents=[
                        FlexIcon(size='sm', url=assetUrl + "star.jpg"),
                        FlexIcon(size='sm', url=assetUrl + "star.jpg"),
                        FlexIcon(size='sm', url=assetUrl + "star.jpg"),
                        FlexIcon(size='sm', url=assetUrl + "star.jpg"),
                        FlexIcon(size='sm', url=assetUrl + "star.jpg"),
                        FlexText(text='5.0', size='sm', color='#999999', margin='md', flex=0),
                    ]),
                    FlexBox(layout='vertical', margin='lg', spacing='sm', contents=[
                        FlexBox(layout='baseline', spacing='sm', contents=[FlexText(text='地點：', color='#aaaaaa', size='sm', flex=1), FlexText(text='彰化, 台灣', wrap=True, color='#666666', size='sm', flex=5)]),
                        FlexBox(layout='baseline', spacing='sm', contents=[FlexText(text='時間：', color='#aaaaaa', size='sm', flex=1), FlexText(text='9:00 - 17:00', wrap=True, color='#666666', size='sm', flex=5)]),
                    ]),
                ]),
                footer=FlexBox(layout='vertical', spacing='sm', contents=[
                    FlexButton(style='link', height='sm', action=URIAction(label='電話聯絡', uri='tel:0963660838')),
                    FlexSeparator(),
                    FlexButton(style='link', height='sm', action=URIAction(label='官方網站', uri='https://dreamcoder.online/chatgpt-ai-bot/')),
                ]),
            )
            line_bot_api.reply_message(ReplyMessageRequest(reply_token=event.reply_token, messages=[FlexMessage(alt_text="FlexBubble", contents=bubble)]))

        elif msg == "商品資訊":
            api_instance.show_loading_animation(loading)
            bubble = FlexBubble(
                direction='ltr',
                hero=FlexImage(url=assetUrl + "chatbot.jpg", size='full', aspect_ratio='1:1', aspect_mode='cover', action=URIAction(uri='https://dreamcoder.online/chatgpt-ai-bot/', label='action')),
                body=FlexBox(layout='vertical', spacing='md', contents=[
                    FlexText(text='ChatGPT客製化機器人', weight='bold', size='xl'),
                    FlexBox(layout='vertical', spacing='sm', contents=[
                        FlexBox(layout='baseline', contents=[FlexIcon(url=assetUrl + "star.jpg"), FlexText(text='$1,000', size='md', color='#999999', margin='sm'), FlexText(text='個人方案', size='sm', color='#AAAAAA', align='end')]),
                        FlexBox(layout='baseline', contents=[FlexIcon(url=assetUrl + "star.jpg"), FlexText(text='$2,500', size='md', color='#999999', margin='sm'), FlexText(text='小商家方案', size='sm', color='#AAAAAA', align='end')]),
                        FlexBox(layout='baseline', contents=[FlexIcon(url=assetUrl + "star.jpg"), FlexText(text='$5,000', size='md', color='#999999', margin='sm'), FlexText(text='中小型企業方案', size='sm', color='#AAAAAA', align='end')]),
                        FlexBox(layout='baseline', contents=[FlexIcon(url=assetUrl + "star.jpg"), FlexText(text='$20,000', size='md', color='#999999', margin='sm'), FlexText(text='大型企業方案', size='sm', color='#AAAAAA', align='end')]),
                    ]),
                    FlexText(text='展現獨特品牌，一人當萬人用。', size='xxs', color='#AAAAAA', wrap=True),
                ]),
                footer=FlexBox(layout='vertical', contents=[
                    FlexButton(style='primary', action=URIAction(label='購買連結', uri='https://dreamcoder.online/chatgpt-ai-bot/')),
                ]),
            )
            line_bot_api.reply_message(ReplyMessageRequest(reply_token=event.reply_token, messages=[FlexMessage(alt_text="FlexBubble", contents=bubble)]))

        elif msg == "QR掃碼":
            api_instance.show_loading_animation(loading)
            bubble = FlexBubble(
                direction='ltr',
                header=FlexBox(layout='vertical', contents=[FlexText(text='展示圖', size='sm', color='#AAAAAA', weight='bold')]),
                hero=FlexImage(url=assetUrl + "dreamcoder-website.jpg", size='full', aspect_mode='fit'),
            )
            line_bot_api.reply_message(ReplyMessageRequest(reply_token=event.reply_token, messages=[FlexMessage(alt_text="FlexBubble", contents=bubble)]))

        elif msg == "商品輪播":
            api_instance.show_loading_animation(loading)
            store_card = FlexBubble(
                direction='ltr',
                hero=FlexImage(url=assetUrl + "dreamcoder.jpg", size='full', aspect_ratio='3:2', aspect_mode='cover', action=URIAction(uri='https://dreamcoder.online/chatgpt-ai-bot/', label='label')),
                body=FlexBox(layout='vertical', contents=[
                    FlexText(text='DreamCoder 編夢者', weight='bold', size='xl'),
                    FlexBox(layout='baseline', margin='md', contents=[
                        FlexIcon(size='sm', url=assetUrl + "star.jpg"),
                        FlexIcon(size='sm', url=assetUrl + "star.jpg"),
                        FlexIcon(size='sm', url=assetUrl + "star.jpg"),
                        FlexIcon(size='sm', url=assetUrl + "star.jpg"),
                        FlexIcon(size='sm', url=assetUrl + "star.jpg"),
                        FlexText(text='5.0', size='sm', color='#999999', margin='md', flex=0),
                    ]),
                    FlexBox(layout='vertical', margin='lg', spacing='sm', contents=[
                        FlexBox(layout='baseline', spacing='sm', contents=[FlexText(text='地點：', color='#aaaaaa', size='sm', flex=1), FlexText(text='彰化, 台灣', wrap=True, color='#666666', size='sm', flex=5)]),
                        FlexBox(layout='baseline', spacing='sm', contents=[FlexText(text='時間：', color='#aaaaaa', size='sm', flex=1), FlexText(text='9:00 - 17:00', wrap=True, color='#666666', size='sm', flex=5)]),
                    ]),
                ]),
                footer=FlexBox(layout='vertical', spacing='sm', contents=[
                    FlexButton(style='link', height='sm', action=URIAction(label='電話聯絡', uri='tel:0963660838')),
                    FlexSeparator(),
                    FlexButton(style='link', height='sm', action=URIAction(label='官方網站', uri='https://dreamcoder.online/chatgpt-ai-bot/')),
                ]),
            )
            product_card = FlexBubble(
                direction='ltr',
                hero=FlexImage(url=assetUrl + "chatbot.jpg", size='full', aspect_ratio='1:1', aspect_mode='cover', action=URIAction(uri='https://dreamcoder.online/chatgpt-ai-bot/', label='action')),
                body=FlexBox(layout='vertical', spacing='md', contents=[
                    FlexText(text='ChatGPT客製化機器人', weight='bold', size='xl'),
                    FlexBox(layout='vertical', spacing='sm', contents=[
                        FlexBox(layout='baseline', contents=[FlexIcon(url=assetUrl + "star.jpg"), FlexText(text='$1,000', size='md', color='#999999', margin='sm'), FlexText(text='個人方案', size='sm', color='#AAAAAA', align='end')]),
                        FlexBox(layout='baseline', contents=[FlexIcon(url=assetUrl + "star.jpg"), FlexText(text='$2,500', size='md', color='#999999', margin='sm'), FlexText(text='小商家方案', size='sm', color='#AAAAAA', align='end')]),
                        FlexBox(layout='baseline', contents=[FlexIcon(url=assetUrl + "star.jpg"), FlexText(text='$5,000', size='md', color='#999999', margin='sm'), FlexText(text='中小型企業方案', size='sm', color='#AAAAAA', align='end')]),
                        FlexBox(layout='baseline', contents=[FlexIcon(url=assetUrl + "star.jpg"), FlexText(text='$20,000', size='md', color='#999999', margin='sm'), FlexText(text='大型企業方案', size='sm', color='#AAAAAA', align='end')]),
                    ]),
                    FlexText(text='展現獨特品牌，一人當萬人用。', size='xxs', color='#AAAAAA', wrap=True),
                ]),
                footer=FlexBox(layout='vertical', contents=[
                    FlexButton(style='primary', action=URIAction(label='購買連結', uri='https://dreamcoder.online/chatgpt-ai-bot/')),
                ]),
            )
            bubble = FlexCarousel(contents=[store_card, product_card])
            line_bot_api.reply_message(ReplyMessageRequest(reply_token=event.reply_token, messages=[FlexMessage(alt_text="FlexBubble", contents=bubble)]))

        # ── Rich Menu 管理 ────────────────────────────────────────
        elif msg == 'crm':
            api_instance.show_loading_animation(loading)
            with ApiClient(configuration) as api_client2:
                line_bot_api2 = MessagingApi(api_client2)
                line_bot_blob_api = MessagingApiBlob(api_client2)

                def _build_areas(obj):
                    return [RichMenuArea(
                        bounds=RichMenuBounds(x=a['bounds']['x'], y=a['bounds']['y'], width=a['bounds']['width'], height=a['bounds']['height']),
                        action=create_action(a['action'])
                    ) for a in obj['areas']]

                obj_a = rich_menu_object_a_json()
                menu_a_id = line_bot_api2.create_rich_menu(RichMenuRequest(
                    size=RichMenuSize(width=obj_a['size']['width'], height=obj_a['size']['height']),
                    selected=obj_a['selected'], name=obj_a['name'], chat_bar_text=obj_a['name'],
                    areas=_build_areas(obj_a)
                )).rich_menu_id
                with open(image_A_path, 'rb') as f:
                    line_bot_blob_api.set_rich_menu_image(rich_menu_id=menu_a_id, body=bytearray(f.read()), _headers={'Content-Type': 'image/png'})

                obj_b = rich_menu_object_b_json()
                menu_b_id = line_bot_api2.create_rich_menu(RichMenuRequest(
                    size=RichMenuSize(width=obj_b['size']['width'], height=obj_b['size']['height']),
                    selected=obj_b['selected'], name=obj_b['name'], chat_bar_text=obj_b['name'],
                    areas=_build_areas(obj_b)
                )).rich_menu_id
                with open(image_B_path, 'rb') as f:
                    line_bot_blob_api.set_rich_menu_image(rich_menu_id=menu_b_id, body=bytearray(f.read()), _headers={'Content-Type': 'image/png'})

                line_bot_api2.set_default_rich_menu(rich_menu_id=menu_a_id)
                line_bot_api2.create_rich_menu_alias(CreateRichMenuAliasRequest(rich_menu_alias_id='richmenu-alias-a', rich_menu_id=menu_a_id))
                line_bot_api2.create_rich_menu_alias(CreateRichMenuAliasRequest(rich_menu_alias_id='richmenu-alias-b', rich_menu_id=menu_b_id))
                line_bot_api2.reply_message(ReplyMessageRequest(reply_token=event.reply_token, messages=[TextMessage(text="Menu create success!")]))

        elif msg == 'drm':
            api_instance.show_loading_animation(loading)
            with ApiClient(configuration) as api_client2:
                line_bot_api2 = MessagingApi(api_client2)
                for alias in line_bot_api2.get_rich_menu_alias_list().aliases:
                    line_bot_api2.delete_rich_menu_alias(alias.rich_menu_alias_id)
                    line_bot_api2.delete_rich_menu(alias.rich_menu_id)
                line_bot_api2.reply_message(ReplyMessageRequest(reply_token=event.reply_token, messages=[TextMessage(text="Menu delete success!")]))

        # ── Claude AI（fallback）─────────────────────────────────
        else:
            api_instance.show_loading_animation(loading)
            if not chatBot.checkPerson(person_id):
                chatBot.resetConv(person_id)
            answer = chatBot.read_chatbot_reply(msg, person_id)
            line_bot_api.reply_message(ReplyMessageRequest(
                reply_token=event.reply_token,
                messages=[TextMessage(text=answer, quick_reply=general_quick_reply)]
            ))

        return "ok"


@handler.add(PostbackEvent)
def handle_postback(event):
    with ApiClient(configuration) as api_client:
        api_instance = AsyncMessagingApi(api_client)
        api_instance.show_loading_animation(ShowLoadingAnimationRequest(chatId=event.source.user_id, loadingSeconds=5))
        line_bot_api = MessagingApi(api_client)

        if event.postback.data == 'datetime_postback':
            line_bot_api.reply_message(ReplyMessageRequest(
                reply_token=event.reply_token,
                messages=[TextMessage(text=f"時間：{event.postback.params['datetime']}")]
            ))
        elif event.postback.data == 'date_postback':
            line_bot_api.reply_message(ReplyMessageRequest(
                reply_token=event.reply_token,
                messages=[TextMessage(text=f"時間：{event.postback.params['date']}")]
            ))
        else:
            dataList = event.postback.data.split('&')
            if len(dataList) > 1:
                parts = [e.split('=') for e in dataList]
                answer = "收到來自" + "、".join(f"{p[0]} - {p[1]}" for p in parts) + "的消息，回應動作皆可以進行深入互動、串接、分析、保存等功能。"
                line_bot_api.reply_message(ReplyMessageRequest(
                    reply_token=event.reply_token,
                    messages=[TextMessage(text=answer)]
                ))


class LineApi:

    def handle(self, body, signature):
        try:
            handler.handle(body, signature)
        except InvalidSignatureError:
            abort(400)
