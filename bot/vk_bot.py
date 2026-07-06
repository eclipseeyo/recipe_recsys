import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT_DIR))

import random

import vk_api
from vk_api.bot_longpoll import VkBotLongPoll, VkBotEventType

from app.config import settings
from bot.handlers import handle_message


def send_message(vk, user_id: int, text: str, keyboard=None):
    vk.messages.send(
        user_id=user_id,
        message=text,
        random_id=random.randint(1, 2_000_000_000),
        keyboard=keyboard
    )


def main():
    vk_session = vk_api.VkApi(token=settings.VK_GROUP_TOKEN)
    vk = vk_session.get_api()

    longpoll = VkBotLongPoll(
        vk_session,
        settings.VK_GROUP_ID
    )

    print("VK bot started")

    for event in longpoll.listen():
        if event.type != VkBotEventType.MESSAGE_NEW:
            continue

        message = event.object.message

        vk_user_id = message["from_id"]
        text = message["text"].strip()

        def send(to_user_id: int, message_text: str, keyboard=None):
            send_message(
                vk=vk,
                user_id=to_user_id,
                text=message_text,
                keyboard=keyboard
            )

        try:
            handle_message(
                vk_user_id=vk_user_id,
                text=text,
                send=send
            )

        except Exception as error:
            print("Bot error:", error)

            send(
                vk_user_id,
                "Произошла ошибка. Попробуй ещё раз или напиши «начать»."
            )


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("VK bot stopped")