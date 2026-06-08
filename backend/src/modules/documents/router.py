import uuid
import os
import tempfile
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from src.db.postgres import get_session
from src.db.vector import get_vector_store_async, DEFAULT_COLLECTION
from src.utils.file_loader import load_and_split

router = APIRouter(prefix="/documents", tags=["documents"])


@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    collection: str = Form(DEFAULT_COLLECTION),
    session: AsyncSession = Depends(get_session),
):
    """Upload a document file, parse, chunk, and index in PGVector."""
    if not file.filename:
        raise HTTPException(status_code=400, detail="文件名不能为空")

    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in (".pdf", ".md", ".txt", ".docx"):
        raise HTTPException(status_code=400, detail=f"不支持的格式: {ext}")

    doc_id = str(uuid.uuid4())

    # 1. Save to temp file
    with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = tmp.name

    try:
        # 2. Load and chunk
        chunks = load_and_split(tmp_path, file.filename)
        if not chunks:
            raise HTTPException(status_code=400, detail="文件内容为空或解析失败")

        # 3. Track in PostgreSQL
        await session.execute(
            text("INSERT INTO documents (id, filename, collection, chunk_count) VALUES (:id, :fn, :coll, :cnt)"),
            {"id": doc_id, "fn": file.filename, "coll": collection, "cnt": len(chunks)}
        )
        await session.commit()

        # 4. Insert chunks into PGVector
        for chunk in chunks:
            chunk.metadata.update({
                "doc_id": doc_id,
                "filename": file.filename,
                "type": "document",
            })
        vector_store = await get_vector_store_async(collection)
        await vector_store.aadd_documents(chunks)

        return {
            "id": doc_id,
            "filename": file.filename,
            "collection": collection,
            "chunks": len(chunks),
        }
    finally:
        os.unlink(tmp_path)


@router.get("")
async def list_documents(collection: str | None = None, session: AsyncSession = Depends(get_session)):
    """List all uploaded documents."""
    if collection:
        result = await session.execute(
            text("SELECT id, filename, collection, chunk_count, created_at FROM documents WHERE collection = :coll ORDER BY created_at DESC"),
            {"coll": collection}
        )
    else:
        result = await session.execute(
            text("SELECT id, filename, collection, chunk_count, created_at FROM documents ORDER BY created_at DESC")
        )
    rows = result.fetchall()
    return {"documents": [
        {"id": r[0], "filename": r[1], "collection": r[2], "chunks": r[3], "created_at": str(r[4]) if r[4] else None}
        for r in rows
    ]}


@router.delete("/{doc_id}")
async def delete_document(doc_id: str, session: AsyncSession = Depends(get_session)):
    """Delete a document."""
    await session.execute(text("DELETE FROM documents WHERE id = :id"), {"id": doc_id})
    await session.commit()
    return {"deleted": doc_id}
