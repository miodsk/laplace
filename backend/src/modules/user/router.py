from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from src.db.postgres import get_session

router = APIRouter(prefix="/threads", tags=["threads"])


@router.get("")
async def list_threads(session: AsyncSession = Depends(get_session)):
    """查询所有 thread_id（去重）"""
    result = await session.execute(
        text("SELECT DISTINCT thread_id FROM public.checkpoints ORDER BY thread_id")
    )
    threads = [row[0] for row in result.fetchall()]
    return {"threads": threads}


@router.delete("/{thread_id}")
async def delete_thread(thread_id: str, session: AsyncSession = Depends(get_session)):
    """删除指定 thread_id 的所有数据"""
    await session.execute(
        text("DELETE FROM public.checkpoint_writes WHERE thread_id = :tid"),
        {"tid": thread_id},
    )
    await session.execute(
        text("DELETE FROM public.checkpoints WHERE thread_id = :tid"),
        {"tid": thread_id},
    )
    await session.commit()
    return {"deleted": thread_id}
