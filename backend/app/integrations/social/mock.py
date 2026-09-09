from datetime import timedelta
from app.models import now
from .base import SocialConnector, SocialPost, SocialComment

DEMO_COMMENTS = [
    (
        "Алия Нурлан",
        "aliya_n",
        "Ищу хорошую бригаду для ремонта квартиры в Астане, нужно начать срочно в этом месяце. Бюджет 5 млн тенге.",
    ),
    (
        "Дмитрий Волков",
        "d.volkov",
        "Посоветуйте мастеров для ремонта двушки в Астане. Хотим начать в этом месяце.",
    ),
    (
        "Асем Садыкова",
        "asem.s",
        "Сколько примерно стоит такой ремонт? Планируем квартиру в Астане.",
    ),
    ("Марат Омаров", "marat.o", "Кто занимается ремонтом под ключ? Ищу подрядчика в Астане."),
    (
        "Елена Ким",
        "elena.k",
        "Готовы заказать дизайн интерьера и ремонт квартиры в Астане. Срочно, бюджет 8 млн.",
    ),
    ("Алексей Петров", "alex.p", "Красиво получилось 🔥"),
    ("Диана Ахметова", "diana.a", "Нужна бригада для ремонта квартиры. Астана, начать срочно."),
    ("Руслан Исаев", "ruslan.i", "Ищу ремонт под ключ в Астане, подскажите цену."),
    ("Анна Ли", "anna.l", "Посоветуйте ремонтную бригаду в Астане, планируем в этом месяце."),
    ("Тимур Бек", "timur.b", "Сколько стоит дизайн интерьера?"),
    ("Ольга Миронова", "olga.m", "Хочу заказать ремонт квартиры в Астане, бюджет 4 млн тенге."),
    ("Нурлан", "nurlan", "Ищу строителей для ремонта квартиры. Нужны в этом месяце в Астане."),
    ("Виктор", "viktor", "Реклама! Заработок без вложений, переходи по ссылке!"),
    ("Светлана", "sveta", "Спасибо за полезное видео"),
    ("Игорь", "igor", "Ужасный ремонт, всё отвалилось"),
    ("Аружан", "aruzhan", "Ищу бригаду для ремонта квартиры в Астане."),
]


class MockSocialConnector(SocialConnector):
    async def validate_source(self, source):
        return bool(source.external_id)

    async def fetch_posts(self, source):
        return [
            SocialPost(
                external_id="demo-post-" + source.external_id,
                title="Ремонт квартиры: от идеи до новоселья",
                content="Ремонт квартир и дизайн интерьера в Астане",
                author="Студия пространства",
                published_at=now() - timedelta(days=14),
                meta={"demo": True},
            )
        ]

    async def fetch_comments(self, post):
        return [
            SocialComment(
                external_id=f"demo-{i}",
                text=t,
                author_name=n,
                author_username=u,
                published_at=now() - timedelta(days=(len(DEMO_COMMENTS) - i) // 2, hours=i),
                meta={"demo": True},
            )
            for i, (n, u, t) in enumerate(DEMO_COMMENTS)
        ]
