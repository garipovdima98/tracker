# backend/routers/auth.py
from datetime import datetime

from fastapi import APIRouter, HTTPException, Response, Cookie, Depends

from backend.db import read_one, write_transaction, last_insert_id
from backend.schemas import RegisterIn, LoginIn, UpdateProfileIn, ChangePasswordIn
from backend.security import (
    hash_password, verify_password, make_session, read_session,
    SESSION_COOKIE, SESSION_MAX_AGE,
)
from backend.services.xp_service import xp_for_level

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register")
def register(data: RegisterIn, response: Response):
    if read_one("SELECT Код_пользователя FROM [Пользователи] WHERE Логин=?", (data.login,)):
        raise HTTPException(400, "Логин уже занят")
    if read_one("SELECT Код_пользователя FROM [Пользователи] WHERE Почта=?", (data.email,)):
        raise HTTPException(400, "Email уже используется")

    def _tx(cur):
        now = datetime.now()
        cur.execute(
            "INSERT INTO [Пользователи] (Логин, Почта, Пароль, Дата_регистрации) "
            "VALUES (?,?,?,?)",
            data.login, data.email, hash_password(data.password), now,
        )
        user_id = last_insert_id(cur)

        cur.execute(
            """INSERT INTO [Персонажи]
               (Код_пользователя, Имя_героя, Класс_героя, Уровень,
                Текущий_опыт, Опыт_до_уровня, Текущее_здоровье, Макс_здоровье, Золото)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            user_id, data.hero_name, data.hero_class,
            1, 0, xp_for_level(1), 100, 100, 50,
        )
        return user_id

    user_id = write_transaction(_tx)

    response.set_cookie(
        SESSION_COOKIE, make_session(user_id),
        max_age=SESSION_MAX_AGE, httponly=True, samesite="lax",
    )
    return {"ok": True, "user_id": user_id}


@router.post("/login")
def login(data: LoginIn, response: Response):
    # ⭐ Ищем по логину ИЛИ по почте
    row = read_one(
        "SELECT Код_пользователя AS uid, Пароль AS pwd "
        "FROM [Пользователи] WHERE Логин=? OR Почта=?",
        (data.login, data.login), # Передаем введенное значение дважды
    )
    if not row or not verify_password(data.password, row["pwd"]):
        raise HTTPException(401, "Неверный логин/почта или пароль")

    response.set_cookie(
        SESSION_COOKIE, make_session(row["uid"]),
        max_age=SESSION_MAX_AGE, httponly=True, samesite="lax",
    )
    return {"ok": True, "user_id": row["uid"]}


@router.post("/logout")
def logout(response: Response):
    response.delete_cookie(SESSION_COOKIE)
    return {"ok": True}


def current_user_id(session: str | None = Cookie(default=None, alias=SESSION_COOKIE)) -> int:
    if not session:
        raise HTTPException(401, "Не авторизован")
    uid = read_session(session)
    if not uid:
        raise HTTPException(401, "Сессия истекла")
    return uid


@router.get("/me")
def me(uid: int = Depends(current_user_id)):
    row = read_one(
        "SELECT Код_пользователя AS id, Логин AS login, Почта AS email "
        "FROM [Пользователи] WHERE Код_пользователя=?",
        (uid,),
    )
    if not row:
        raise HTTPException(401, "Пользователь не найден")
    return row


@router.put("/profile")
def update_profile(data: UpdateProfileIn, uid: int = Depends(current_user_id)):
    def _tx(cur):
        cur.execute(
            "UPDATE [Персонажи] SET Имя_героя=? WHERE Код_пользователя=?",
            data.hero_name, uid,
        )
        return {"ok": True, "hero_name": data.hero_name}
    return write_transaction(_tx)


@router.put("/password")
def change_password(data: ChangePasswordIn, uid: int = Depends(current_user_id)):
    row = read_one("SELECT Пароль FROM [Пользователи] WHERE Код_пользователя=?", (uid,))
    if not row or not verify_password(data.old_password, row["Пароль"]):
        raise HTTPException(400, "Неверный старый пароль")

    def _tx(cur):
        cur.execute(
            "UPDATE [Пользователи] SET Пароль=? WHERE Код_пользователя=?",
            hash_password(data.new_password), uid,
        )
        return {"ok": True}
    return write_transaction(_tx)