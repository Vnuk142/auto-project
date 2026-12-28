"""Card metadata. Individual answers stay in the Mini App."""
from bot.tasks import TASKS

# Shared topics require both players. A suffix M/F names the person initiating
# the action, not the player drawing the card.
SHARED = {
    "touch": "Объятия и прикосновения",
    "kiss": "Поцелуи",
    "role": "Ролевые игры и позирование",
    "film": "Совместный просмотр фильмов для взрослых",
    "fingerFself": "Она использует пальцы для вагинального проникновения сама",
    "selfchest": "Она ласкает свою грудь при нём",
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
    for gender, positions in TASKS[level].items():
        source = private_cards(gender)
        result[gender] = [
            {"text": source[pos][1], "tags": source[pos][0].split("+")}
            for pos in positions
        ]
    return result
