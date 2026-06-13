from __future__ import annotations

import base64
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import streamlit as st


# ---------------------------------------------------------------------------
# Page configuration
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="Pair Compass",
    page_icon="💗",
    layout="wide",
    initial_sidebar_state="expanded",
)

BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "assets"


# ---------------------------------------------------------------------------
# Questionnaire model
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Question:
    id: str
    category: str
    title: str
    note: str


QUESTIONS: tuple[Question, ...] = (
    Question(
        "talk-fantasies",
        "Разговор",
        "Спокойно обсудить фантазии друг друга без обязательства воплощать их",
        "Любую тему можно остановить обсуждать в любой момент.",
    ),
    Question(
        "romantic-setting",
        "Атмосфера",
        "Устроить заранее подготовленный романтический вечер с новой атмосферой",
        "Например, музыка, приглушенный свет, массаж или совместно выбранный сценарий.",
    ),
    Question(
        "toys-together",
        "Аксессуары",
        "Попробовать интимные игрушки вместе",
        "Только после обсуждения комфорта, гигиены и личных границ.",
    ),
    Question(
        "choose-accessory",
        "Аксессуары",
        "Вместе выбрать новый интимный аксессуар для пары",
        "Совместный выбор помогает заранее договориться о допустимых вариантах.",
    ),
    Question(
        "roleplay",
        "Сценарии",
        "Попробовать ролевой сценарий или костюмы",
        "Сценарий должен быть комфортным и добровольным для обоих партнеров.",
    ),
    Question(
        "light-restraint",
        "Границы",
        "Обсудить легкие элементы контроля или фиксации",
        "Только с заранее согласованными правилами, стоп-словом и возможностью немедленно остановиться.",
    ),
    Question(
        "hotel-weekend",
        "Места",
        "Устроить свидание в отеле или короткую поездку для двоих",
        "Новая обстановка может быть частью романтической фантазии.",
    ),
    Question(
        "home-location",
        "Места",
        "Попробовать новое приватное место дома",
        "Важно сохранить комфорт, безопасность и приватность.",
    ),
    Question(
        "private-outdoors",
        "Места",
        "Обсудить близость на природе в действительно приватном и разрешенном месте",
        "Только там, где это законно, безопасно и не затрагивает других людей.",
    ),
    Question(
        "nudist-beach",
        "Места",
        "Обсудить фантазию о близости на нудистском пляже",
        "Речь только о законном месте, приватности и уважении к правилам пляжа и окружающим.",
    ),
    Question(
        "watch-content",
        "Совместный опыт",
        "Вместе посмотреть эротический контент, выбранный обоими партнерами",
        "Подходит только контент с участием совершеннолетних и с согласованными границами.",
    ),
    Question(
        "photo-discussion",
        "Приватность",
        "Обсудить создание личных фото только для пары",
        "Нужны явное согласие, безопасное хранение и право удалить материалы в любой момент.",
    ),
    Question(
        "club-observe",
        "Новые форматы",
        "Посетить тематическое мероприятие для взрослых только как наблюдатели",
        "Без обязательства участвовать и с заранее оговоренным правом уйти в любой момент.",
    ),
    Question(
        "another-adult",
        "Новые форматы",
        "Обсудить фантазию о приглашении еще одного совершеннолетнего человека",
        "Только при добровольном согласии всех участников и после подробного обсуждения границ.",
    ),
    Question(
        "group-experience",
        "Новые форматы",
        "Обсудить фантазию о групповом опыте с совершеннолетними участниками",
        "Совпадение означает только тему для спокойного разговора, а не согласие на действие.",
    ),
    Question(
        "swinging",
        "Новые форматы",
        "Обсудить фантазию о свинге или обмене партнерами",
        "Совпадение означает только возможность обсудить идею и границы.",
    ),
)

CHOICES: tuple[tuple[str, str, str], ...] = (
    ("interested", "💗 Интересно", "Я открыт(а) к спокойному обсуждению этой идеи."),
    ("discuss", "💬 Можно обсудить", "Только после разговора о границах и условиях."),
    ("not_for_me", "🛡️ Не для меня", "Эта тема не должна появляться в совпадениях."),
    ("skip", "⏭️ Пропустить", "Я не хочу отвечать на этот вопрос."),
)

MATCHABLE_CHOICES = {"interested", "discuss"}


# ---------------------------------------------------------------------------
# Session helpers
# ---------------------------------------------------------------------------

DEFAULT_STATE: dict[str, Any] = {
    "screen": "consent",
    "consent_accepted": False,
    "partner": 1,
    "survey_index": 0,
    "answers_1": {},
    "answers_2": {},
    "completed_1": False,
    "completed_2": False,
}


def ensure_state() -> None:
    for key, value in DEFAULT_STATE.items():
        if key not in st.session_state:
            # Copy mutable defaults so each browser session gets its own objects.
            st.session_state[key] = value.copy() if isinstance(value, dict) else value


def reset_session() -> None:
    for key, value in DEFAULT_STATE.items():
        st.session_state[key] = value.copy() if isinstance(value, dict) else value
    st.rerun()


def set_screen(screen: str) -> None:
    st.session_state.screen = screen
    st.rerun()


def answers_for(partner: int) -> dict[str, str]:
    return st.session_state[f"answers_{partner}"]


def completed(partner: int) -> bool:
    return bool(st.session_state[f"completed_{partner}"])


def answer_progress(partner: int) -> float:
    return len(answers_for(partner)) / len(QUESTIONS)


def first_unanswered_index(partner: int) -> int:
    partner_answers = answers_for(partner)
    for index, question in enumerate(QUESTIONS):
        if question.id not in partner_answers:
            return index
    return 0


def current_partner() -> int | None:
    if not completed(1):
        return 1
    if not completed(2):
        return 2
    return None


def matched_questions() -> list[Question]:
    first = answers_for(1)
    second = answers_for(2)
    return [
        question
        for question in QUESTIONS
        if first.get(question.id) in MATCHABLE_CHOICES
        and second.get(question.id) in MATCHABLE_CHOICES
    ]


def start_or_resume(partner: int) -> None:
    st.session_state.partner = partner
    st.session_state.survey_index = first_unanswered_index(partner)
    st.session_state.screen = "survey"
    st.rerun()


def finish_current_partner() -> None:
    partner = int(st.session_state.partner)
    st.session_state[f"completed_{partner}"] = True
    st.session_state.screen = "handoff"
    st.rerun()


# ---------------------------------------------------------------------------
# Presentation helpers
# ---------------------------------------------------------------------------

def asset_data_uri(filename: str, mime_type: str) -> str:
    data = (ASSETS_DIR / filename).read_bytes()
    encoded = base64.b64encode(data).decode("ascii")
    return f"data:{mime_type};base64,{encoded}"


def inject_theme() -> None:
    logo_uri = asset_data_uri("logo.svg", "image/svg+xml")
    hero_uri = asset_data_uri("hero.svg", "image/svg+xml")

    st.markdown(
        f"""
        <style>
        :root {{
            --pc-ink: #f9eef6;
            --pc-muted: #cbb9c7;
            --pc-panel: rgba(26, 13, 34, 0.78);
            --pc-panel-soft: rgba(46, 20, 52, 0.56);
            --pc-border: rgba(224, 166, 94, 0.34);
            --pc-gold: #e5ad69;
            --pc-rose: #d96a92;
            --pc-wine: #7f1f5f;
            --pc-deep: #0d0815;
        }}

        .stApp {{
            background:
                radial-gradient(circle at 14% 0%, rgba(100, 39, 103, 0.30), transparent 30rem),
                radial-gradient(circle at 92% 12%, rgba(157, 62, 91, 0.20), transparent 32rem),
                linear-gradient(145deg, #080711 0%, #12091b 52%, #090712 100%);
            color: var(--pc-ink);
        }}

        [data-testid="stHeader"] {{
            background: transparent;
        }}

        [data-testid="stSidebar"] {{
            background:
                linear-gradient(180deg, rgba(10, 8, 20, 0.98), rgba(20, 10, 28, 0.97)),
                url("{hero_uri}");
            border-right: 1px solid var(--pc-border);
        }}

        [data-testid="stSidebar"] * {{
            color: var(--pc-ink);
        }}

        .block-container {{
            max-width: 1220px;
            padding-top: 2rem;
            padding-bottom: 3rem;
        }}

        h1, h2, h3 {{
            color: #f7dfbf !important;
            letter-spacing: 0.01em;
        }}

        p, li {{
            color: var(--pc-muted);
        }}

        .pc-logo {{
            display: block;
            width: 132px;
            margin: 0 auto 0.6rem auto;
        }}

        .pc-brand {{
            text-align: center;
            color: #f2c181;
            font-family: Georgia, serif;
            font-size: 1.55rem;
            letter-spacing: 0.13em;
            margin-bottom: 0.3rem;
        }}

        .pc-tagline {{
            text-align: center;
            color: #cbb9c7;
            font-size: 0.84rem;
            margin-bottom: 1.2rem;
        }}

        .pc-hero {{
            position: relative;
            overflow: hidden;
            min-height: 245px;
            padding: 2rem;
            border: 1px solid var(--pc-border);
            border-radius: 24px;
            background:
                linear-gradient(100deg, rgba(11, 8, 22, 0.98), rgba(28, 14, 34, 0.78), rgba(42, 17, 42, 0.48)),
                url("{hero_uri}");
            background-size: cover;
            background-position: center;
            box-shadow: 0 18px 42px rgba(0, 0, 0, 0.25);
        }}

        .pc-hero h1 {{
            margin: 0 0 0.2rem 0;
            font-family: Georgia, serif;
            font-size: clamp(2.15rem, 5vw, 4.5rem);
            letter-spacing: 0.08em;
            color: #f2c181 !important;
        }}

        .pc-hero .pc-kicker {{
            color: #f7dfbf;
            font-size: 1.05rem;
            margin-bottom: 0.4rem;
        }}

        .pc-hero .pc-copy {{
            max-width: 610px;
            color: #d5c6d1;
            line-height: 1.65;
        }}

        .pc-card {{
            border: 1px solid var(--pc-border);
            border-radius: 19px;
            background: linear-gradient(145deg, var(--pc-panel), var(--pc-panel-soft));
            padding: 1rem 1.1rem;
            box-shadow: 0 12px 28px rgba(0, 0, 0, 0.16);
            margin-bottom: 0.85rem;
        }}

        .pc-card h3 {{
            margin: 0 0 0.55rem 0;
            font-family: Georgia, serif;
        }}

        .pc-card p {{
            margin-bottom: 0;
            line-height: 1.55;
        }}

        .pc-badge {{
            display: inline-flex;
            align-items: center;
            gap: 0.4rem;
            margin-bottom: 0.6rem;
            padding: 0.24rem 0.7rem;
            border-radius: 999px;
            background: rgba(229, 173, 105, 0.12);
            border: 1px solid rgba(229, 173, 105, 0.38);
            color: #efc98f;
            font-size: 0.75rem;
            font-weight: 700;
            letter-spacing: 0.08em;
            text-transform: uppercase;
        }}

        .pc-divider {{
            height: 1px;
            margin: 1.2rem 0;
            background: linear-gradient(90deg, transparent, rgba(229, 173, 105, 0.75), transparent);
        }}

        .pc-metric {{
            border: 1px solid rgba(229, 173, 105, 0.23);
            border-radius: 18px;
            padding: 1rem;
            background: rgba(35, 16, 43, 0.64);
            min-height: 134px;
        }}

        .pc-metric strong {{
            display: block;
            color: #f7dfbf;
            font-size: 1.05rem;
            margin-bottom: 0.4rem;
        }}

        .pc-metric span {{
            color: #cbb9c7;
            font-size: 0.92rem;
        }}

        .pc-question {{
            border: 1px solid var(--pc-border);
            border-radius: 24px;
            background: linear-gradient(145deg, rgba(33, 14, 42, 0.90), rgba(18, 10, 27, 0.92));
            padding: 1.45rem;
            margin-bottom: 1.1rem;
        }}

        .pc-question h2 {{
            margin: 0.3rem 0 0.7rem 0;
            font-family: Georgia, serif;
        }}

        .pc-note {{
            color: #c9b7c8;
            line-height: 1.55;
        }}

        .pc-handoff {{
            text-align: center;
            padding: 2rem;
            border: 1px solid var(--pc-border);
            border-radius: 26px;
            background: linear-gradient(145deg, rgba(47, 19, 53, 0.88), rgba(15, 10, 25, 0.92));
        }}

        .pc-handoff .pc-icon {{
            font-size: 4rem;
        }}

        .pc-match {{
            border-left: 3px solid var(--pc-rose);
        }}

        .pc-small {{
            color: #bcaabb;
            font-size: 0.86rem;
        }}

        .pc-warning {{
            padding: 0.9rem 1rem;
            border: 1px solid rgba(229, 173, 105, 0.33);
            border-radius: 16px;
            background: rgba(91, 48, 57, 0.26);
            color: #ead3b7;
            line-height: 1.55;
        }}

        .stButton > button, .stDownloadButton > button {{
            width: 100%;
            border-radius: 14px;
            border: 1px solid rgba(233, 164, 103, 0.36);
            background: linear-gradient(90deg, #7d1f5f, #a63b70);
            color: white;
            min-height: 2.8rem;
            font-weight: 700;
            transition: transform 120ms ease, filter 120ms ease;
        }}

        .stButton > button:hover, .stDownloadButton > button:hover {{
            border-color: rgba(247, 199, 130, 0.8);
            filter: brightness(1.08);
            transform: translateY(-1px);
        }}

        [data-testid="stRadio"] label, [data-testid="stCheckbox"] label {{
            color: #f1e7ee !important;
        }}

        [data-testid="stProgress"] > div > div {{
            background: linear-gradient(90deg, #d86a91, #e6ad69);
        }}

        .pc-footer {{
            padding-top: 1rem;
            text-align: center;
            color: #aa8e9f;
            font-size: 0.82rem;
        }}

        @media (max-width: 760px) {{
            .block-container {{
                padding-top: 1rem;
                padding-left: 1rem;
                padding-right: 1rem;
            }}

            .pc-hero {{
                padding: 1.2rem;
                min-height: 225px;
            }}
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_brand() -> None:
    logo_uri = asset_data_uri("logo.svg", "image/svg+xml")
    st.sidebar.markdown(
        f"""
        <img class="pc-logo" src="{logo_uri}" alt="Pair Compass logo">
        <div class="pc-brand">PAIR COMPASS</div>
        <div class="pc-tagline">Ваши желания. Ваши совпадения.</div>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar() -> None:
    render_brand()

    if not st.session_state.consent_accepted:
        st.sidebar.markdown(
            """
            <div class="pc-card">
                <strong>18+ · приватный сценарий</strong>
                <p class="pc-small">Анкета предназначена только для совершеннолетних партнеров.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    st.sidebar.caption("НАВИГАЦИЯ")
    if st.sidebar.button("⌂  Главная", use_container_width=True):
        set_screen("home")

    if st.sidebar.button("♡  Совпадения", use_container_width=True, disabled=not (completed(1) and completed(2))):
        set_screen("matches")

    st.sidebar.markdown(
        """
        <div class="pc-card">
            <strong>🔒 Приватность MVP</strong>
            <p class="pc-small">
                Ответы не записываются приложением в файл или базу данных.
                Они существуют только в активной сессии Streamlit.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.sidebar.expander("Сбросить текущую сессию"):
        st.caption("Будут удалены ответы обоих партнеров из активной сессии.")
        if st.button("Удалить ответы", type="secondary", use_container_width=True):
            reset_session()


def render_footer() -> None:
    st.markdown(
        """
        <div class="pc-footer">
            ❦ Pair Compass · гармония желаний, доверия и добровольного согласия ❦
        </div>
        """,
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Screens
# ---------------------------------------------------------------------------

def render_consent() -> None:
    st.markdown(
        """
        <section class="pc-hero">
            <div class="pc-kicker">Добро пожаловать в</div>
            <h1>PAIR COMPASS</h1>
            <p class="pc-copy">
                Приватная анкета для пары. Партнеры отвечают по очереди и не видят
                ответы друг друга. После завершения отображаются только совпавшие темы
                для спокойного разговора.
            </p>
        </section>
        """,
        unsafe_allow_html=True,
    )

    st.write("")
    left, right = st.columns([1.15, 0.85], gap="large")

    with left:
        st.markdown(
            """
            <div class="pc-card">
                <div class="pc-badge">как это работает</div>
                <h3>Два прохождения · один экран совпадений</h3>
                <p>
                    Сначала отвечает Партнер 1, затем устройство передается Партнеру 2.
                    Индивидуальные ответы не отображаются. Совпадение — это только приглашение
                    к разговору, а не автоматическое согласие на действие.
                </p>
            </div>
            <div class="pc-card">
                <div class="pc-badge">важно</div>
                <h3>Добровольность прежде всего</h3>
                <p>
                    Любую тему можно отказаться обсуждать или воплощать. Для любых действий
                    требуется отдельное добровольное согласие всех совершеннолетних участников.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with right:
        st.markdown(
            """
            <div class="pc-card">
                <div class="pc-badge">начало</div>
                <h3>Подтверждение</h3>
                <p>Перед началом отметьте оба пункта.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        adult = st.checkbox("Мне исполнилось 18 лет", key="adult_checkbox")
        consent = st.checkbox(
            "Я понимаю правила добровольного согласия и приватности",
            key="consent_checkbox",
        )

        if st.button("Начать анкету", type="primary", use_container_width=True, disabled=not (adult and consent)):
            st.session_state.consent_accepted = True
            st.session_state.screen = "home"
            st.rerun()

        st.markdown(
            """
            <div class="pc-warning">
                Не вводите имена, контакты или другую идентифицирующую информацию.
                Веб-MVP не предназначен для хранения особо чувствительных данных.
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_home() -> None:
    st.markdown(
        """
        <section class="pc-hero">
            <div class="pc-kicker">PAIR COMPASS</div>
            <h1>АНКЕТА ДЛЯ ПАРЫ</h1>
            <p class="pc-copy">
                Исследуйте желания в спокойном пространстве. Партнеры проходят вопросы
                по очереди. После завершения открываются только совпавшие темы.
            </p>
        </section>
        """,
        unsafe_allow_html=True,
    )

    st.write("")
    first, second = st.columns(2, gap="large")

    for partner, column in ((1, first), (2, second)):
        progress = answer_progress(partner)
        is_done = completed(partner)

        with column:
            status = "Анкета завершена" if is_done else ("Можно продолжить" if progress else "Еще не начато")
            st.markdown(
                f"""
                <div class="pc-card">
                    <div class="pc-badge">партнер {partner}</div>
                    <h3>{status}</h3>
                    <p>Заполнено: {round(progress * 100)}%</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
            st.progress(progress)

    st.write("")
    next_partner = current_partner()

    if next_partner is not None:
        label = "Продолжить" if answer_progress(next_partner) > 0 else "Начать"
        st.markdown(
            f"""
            <div class="pc-card">
                <div class="pc-badge">следующий шаг</div>
                <h3>{label}: Партнер {next_partner}</h3>
                <p>
                    Убедитесь, что экран видит только тот партнер, который сейчас отвечает.
                    Уже сохраненные ответы другого партнера здесь не отображаются.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button(f"{label} анкету Партнера {next_partner}", type="primary", use_container_width=True):
            start_or_resume(next_partner)
    else:
        st.markdown(
            """
            <div class="pc-card">
                <div class="pc-badge">готово</div>
                <h3>Обе анкеты завершены</h3>
                <p>Теперь можно открыть только совпавшие темы для разговора.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button("Показать совпадения", type="primary", use_container_width=True):
            set_screen("matches")

    st.markdown('<div class="pc-divider"></div>', unsafe_allow_html=True)

    c1, c2, c3 = st.columns(3, gap="medium")
    with c1:
        st.markdown(
            """
            <div class="pc-metric">
                <strong>🔒 Без индивидуальных результатов</strong>
                <span>Ответы одного партнера никогда не показываются другому.</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            """
            <div class="pc-metric">
                <strong>♡ Только обоюдные темы</strong>
                <span>В результатах появляются только совпавшие интересы.</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c3:
        st.markdown(
            """
            <div class="pc-metric">
                <strong>⚖ Добровольное согласие</strong>
                <span>Совпадение не заменяет отдельного разговора о границах.</span>
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_survey() -> None:
    partner = int(st.session_state.partner)
    index = int(st.session_state.survey_index)
    question = QUESTIONS[index]
    partner_answers = answers_for(partner)

    st.caption(f"ПАРТНЕР {partner} · ВОПРОС {index + 1} ИЗ {len(QUESTIONS)}")
    st.progress((index + 1) / len(QUESTIONS))

    st.markdown(
        f"""
        <section class="pc-question">
            <div class="pc-badge">{question.category}</div>
            <h2>{question.title}</h2>
            <p class="pc-note">{question.note}</p>
        </section>
        """,
        unsafe_allow_html=True,
    )

    existing = partner_answers.get(question.id)
    choice_ids = [choice_id for choice_id, _, _ in CHOICES]
    choice_labels = {choice_id: f"{label}\n\n{subtitle}" for choice_id, label, subtitle in CHOICES}

    selected = st.radio(
        "Выберите ответ",
        options=choice_ids,
        format_func=lambda item: choice_labels[item],
        index=choice_ids.index(existing) if existing in choice_ids else None,
        key=f"radio_partner_{partner}_{question.id}",
        label_visibility="collapsed",
    )

    back_col, exit_col, next_col = st.columns([1, 1, 1.25], gap="medium")

    with back_col:
        if st.button("← Назад", use_container_width=True, disabled=index == 0):
            st.session_state.survey_index = index - 1
            st.rerun()

    with exit_col:
        if st.button("Закрыть", use_container_width=True):
            st.session_state.screen = "home"
            st.rerun()

    with next_col:
        button_title = "Завершить анкету" if index == len(QUESTIONS) - 1 else "Далее →"
        if st.button(button_title, type="primary", use_container_width=True, disabled=selected is None):
            partner_answers[question.id] = selected

            if index == len(QUESTIONS) - 1:
                finish_current_partner()
            else:
                st.session_state.survey_index = index + 1
                st.rerun()

    st.markdown(
        """
        <div class="pc-warning">
            Совпадение означает только тему для спокойного разговора.
            Любое действие требует отдельного и добровольного согласия.
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_handoff() -> None:
    partner = int(st.session_state.partner)

    if partner == 1:
        message = "Ответы Партнера 1 скрыты. Передайте устройство Партнеру 2."
        button_label = "Закрыть и передать устройство"
    else:
        message = "Ответы Партнера 2 скрыты. Обе анкеты готовы."
        button_label = "Закрыть и перейти к результатам"

    st.markdown(
        f"""
        <section class="pc-handoff">
            <div class="pc-icon">🔐</div>
            <h1>Анкета сохранена в активной сессии</h1>
            <p>{message}</p>
            <p class="pc-small">
                На следующем экране индивидуальные ответы не отображаются.
            </p>
        </section>
        """,
        unsafe_allow_html=True,
    )

    st.write("")
    if st.button(button_label, type="primary", use_container_width=True):
        if partner == 1:
            st.session_state.partner = 2
            st.session_state.screen = "home"
        else:
            st.session_state.screen = "matches"
        st.rerun()


def render_matches() -> None:
    if not (completed(1) and completed(2)):
        st.warning("Сначала завершите обе анкеты.")
        if st.button("Вернуться на главную"):
            set_screen("home")
        return

    matches = matched_questions()

    st.markdown(
        f"""
        <section class="pc-hero">
            <div class="pc-kicker">PAIR COMPASS</div>
            <h1>СОВПАДЕНИЯ: {len(matches)}</h1>
            <p class="pc-copy">
                Здесь отображаются только темы, к которым открыты оба партнера.
                Точные индивидуальные ответы остаются скрытыми.
            </p>
        </section>
        """,
        unsafe_allow_html=True,
    )

    st.write("")

    if not matches:
        st.markdown(
            """
            <div class="pc-card">
                <div class="pc-badge">пустое состояние</div>
                <h3>Совпадений пока нет</h3>
                <p>
                    Это нормальный результат. Приложение не раскрывает несовпавшие ответы
                    и не предлагает оказывать давление на партнера.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    for question in matches:
        st.markdown(
            f"""
            <div class="pc-card pc-match">
                <div class="pc-badge">{question.category}</div>
                <h3>{question.title}</h3>
                <p>
                    Обсудите комфорт, границы и условия отдельно. Совпадение не является
                    автоматическим согласием.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    export_payload = {
        "app": "Pair Compass",
        "matches_count": len(matches),
        "matches": [
            {
                "category": question.category,
                "topic": question.title,
            }
            for question in matches
        ],
        "notice": "Файл содержит только совпавшие темы, без индивидуальных ответов.",
    }

    st.download_button(
        "Скачать только совпадения в JSON",
        data=json.dumps(export_payload, ensure_ascii=False, indent=2),
        file_name="pair-compass-matches.json",
        mime="application/json",
        use_container_width=True,
    )


def main() -> None:
    ensure_state()
    inject_theme()
    render_sidebar()

    screen = st.session_state.screen

    if screen == "consent":
        render_consent()
    elif screen == "home":
        render_home()
    elif screen == "survey":
        render_survey()
    elif screen == "handoff":
        render_handoff()
    elif screen == "matches":
        render_matches()
    else:
        st.session_state.screen = "home"
        st.rerun()

    render_footer()


if __name__ == "__main__":
    main()
