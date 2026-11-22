# backend/routers/tasks.py
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from backend.db import read_query, write_transaction, last_insert_id
from backend.routers.auth import current_user_id
from backend.services.task_service import complete_task
from backend.services.achievement_service import check_achievements

router = APIRouter(prefix="/tasks", tags=["tasks"])


class TaskCreateIn(BaseModel):
    title: str = Field(min_length=1, max_length=150)
    description: str = ""
    task_type: str = Field(default="daily")
    difficulty: str = Field(default="easy")
    xp_reward: int = Field(default=10, ge=0)
    gold_reward: int = Field(default=5, ge=0)
    hp_penalty: int = Field(default=5, ge=0)


@router.get("")
def list_tasks(uid: int = Depends(current_user_id)):
    tasks = read_query(
        """SELECT Код_задачи            AS id,
                  Название              AS title,
                  Описание              AS description,
                  Тип_задачи            AS task_type,
                  Сложность             AS difficulty,
                  Награда_опыт          AS xp_reward,
                  Награда_золото        AS gold_reward,
                  Штраф_здоровье        AS hp_penalty,
                  Серия_дней            AS streak_days,
                  Активна               AS is_active,
                  Дата_создания         AS created_at
           FROM [Задачи]
           WHERE Код_пользователя=? AND Активна=True
           ORDER BY Код_задачи""",
        (uid,),
    )

    today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    for t in tasks:
        done = read_query(
            "SELECT Код_записи FROM [Журнал_выполнения] "
            "WHERE Код_задачи=? AND Дата_отметки=?",
            (t["id"], today),
        )
        t["done_today"] = bool(done)
    return tasks


@router.post("")
def create_task(data: TaskCreateIn, uid: int = Depends(current_user_id)):
    def _tx(cur):
        now = datetime.now()
        cur.execute(
            """INSERT INTO [Задачи]
               (Код_пользователя, Название, Описание, Тип_задачи, Сложность,
                Награда_опыт, Награда_золото, Штраф_здоровье, Серия_дней,
                Активна, Дата_создания)
               VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
            uid, data.title, data.description, data.task_type, data.difficulty,
            data.xp_reward, data.gold_reward, data.hp_penalty,
            0, True, now,
        )
        new_id = last_insert_id(cur)

        # Проверка достижений (Планировщик)
        check_achievements(cur, uid)

        return {"ok": True, "task_id": new_id}

    return write_transaction(_tx)


@router.post("/{task_id}/complete")
def complete(task_id: int, uid: int = Depends(current_user_id)):
    try:
        return complete_task(uid, task_id)
    except ValueError as e:
        raise HTTPException(400, str(e))