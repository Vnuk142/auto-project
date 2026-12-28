"""Card metadata. Individual answers stay in the Mini App."""
from bot.tasks import TASKS

# Shared topics require both players. A suffix M/F names the person initiating
# the action, not the player drawing the card.
SHARED = {
    "talk": "Флирт, взгляды и разговоры о желаниях",
    "touch": "Объятия и прикосновения",
    "kiss": "Поцелуи",
    "dance": "Танец для партнёра или вдвоём",
    "bare": "Раздевание, бельё и нагота",
    "massage": "Массаж",
    "role": "Ролевые игры и позирование",
    "lead": "Команды и передача инициативы",
    "shower": "Совместный душ",
    "film": "Совместный просмотр фильмов для взрослых",
    "fingerFself": "Она использует пальцы для вагинального проникновения сама",
    "selfchest": "Она ласкает свою грудь при нём",
    "mirror": "Зеркало вместо камеры",
    "genital": "Контакт гениталий без проникновения",
    "breasts": "Стимуляция грудью",
    "plug": "Анальная пробка",
    "dildo": "Дилдо",
    "vibe": "Вибратор",
    "sex": "Вагинальное проникновение",
}
DIRECTED = {
    "solo": ["Мастурбировать при партнёре", "Наблюдать за мастурбацией партнёра"],
    "hand": ["Интимные ласки руками", "Принимать интимные ласки руками"],
    "chest": ["Ласкать грудь и соски", "Принимать ласки груди и сосков"],
    "outer": ["Наружные анальные ласки", "Принимать наружные анальные ласки"],
    "anal": ["Анальное проникновение · я в активной роли", "Принимать анальное проникновение"],
    "rim": ["Делать анилингус", "Принимать анилингус"],
    "toy": ["Использовать игрушку на партнёре", "Принимать ласки с игрушкой"],
    "selftoy": ["Использовать игрушку на себе", "Наблюдать за игрой с игрушкой"],
    "slap": ["Лёгкие шлепки по ягодицам", "Получать лёгкие шлепки по ягодицам"],
    "words": ["Говорить откровенные фразы", "Слышать откровенные фразы"],
    "feet": ["Ласки стопами", "Принимать ласки стопами"],



    "nip": ["Легко покусывать соски", "Разрешить лёгкие покусывания сосков"],
    "mouth": ["Касаться губ партнёра пальцами", "Принимать касания губ пальцами"],
}
FIXED = {
    "cunni": ["Делать куннилингус", "Принимать куннилингус"],
    "ballsF": ["Принимать ласки яичек", "Ласкать яички"],
    "fingerM": ["Вагинальное проникновение пальцами", "Принимать вагинальное проникновение пальцами"],
    "oraltoyF": ["Наблюдать за оральной игрой с игрушкой", "Оральная игра с игрушкой"],
    "blow": ["Принимать минет", "Делать минет"],
}
# One group of tags per original card, in deck order.
LEGACY = {
    "easy": [
        "touch+kiss talk kiss kiss touch dance kiss talk touch kiss",
        "touch+kiss talk talk kiss touch touch+role role touch talk talk",
    ],
    "medium": [
        "bare touch+kiss+lead massage+touch bare+touch dance kiss bare touch kiss touch massage+kiss kiss dance+touch",
        "bare dance mouthF+kiss+touch massage+touch bare touch+lead touch+kiss bare kiss touch+dance+lead touch+kiss kiss",
    ],
    "passion": [
        "bare+touch kiss role lead dance+bare touch+talk+mirror kiss bare+talk shower+massage massage+touch kiss kiss+mirror+touch role touch+kiss+lead talk+role",
        "dance+touch bare+touch kiss role bare+role kiss+lead touch+kiss+lead bare+talk kiss+talk massage+role touch+talk bare+dance kiss+lead touch role",
    ],
    "hard": [
        "bare+kiss dance+lead kiss+talk role massage+kiss bare+touch lead+role slapM+touch talk touch+kiss talk talk+role",
        "dance+bare touch talk bare+mirror+role lead dance+touch kiss talk role+lead role+talk touch bare+talk talk",
    ],
}
# The two new groups are part of the existing hard purchase.

import json
import os

# Card text is configured on the service, never in the public client or repository.
TAGS = {'male': ['soloM', 'soloF', 'cunni', 'cunni+role', 'cunni+touch', 'rimM', 'outerM+handM', 'analM+toyM+plug+outerM', 'analM+handM+outerM', 'handM+fingerM', 'toyM+chestM+vibe', 'toyM+vibe', 'chestM+kiss+nipM', 'slapM+touch', 'wordsM', 'film', 'sex+soloF', 'genital', 'genital+outerM', 'handM'], 'female': ['soloF', 'soloM', 'blow', 'blow+ballsF', 'blow', 'rimF', 'soloF+role+touch', 'soloF+fingerFself', 'selftoyF+dildo+oraltoyF', 'selftoyF+dildo+oraltoyF+soloF', 'selftoyF+dildo+soloF+selfchest', 'toyF+vibe', 'handF+ballsF', 'feetF', 'mouthF+touch', 'wordsF', 'handF', 'breasts+touch', 'soloF', 'film']}

def private_cards(gender):
    texts = json.loads(os.environ["PAIR_CARDS_" + gender.upper()])
    if not isinstance(texts, list) or not all(isinstance(t,str) and t.strip() for t in texts):
        raise ValueError("Invalid private deck")
    return list(zip(TAGS[gender], texts, strict=True))

def cards_for(level):
    result = {}
    for idx, gender in enumerate(("male", "female")):
        rows = []
        if level == "hard":
            rows = private_cards(gender)
        else:
            for source in (("passion", "hard") if level == "passion" else (level,)):
                rows.extend(zip(LEGACY[source][idx].split(), TASKS[source][gender], strict=True))
        result[gender] = [{"text": text, "tags": tags.split("+")} for tags, text in rows]
    return result
