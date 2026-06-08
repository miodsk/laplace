import os
import tempfile
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter, MarkdownHeaderTextSplitter

CHUNK_SIZE = 500
CHUNK_OVERLAP = 50

MARKDOWN_HEADERS = [
    ("#", "h1"),
    ("##", "h2"),
    ("###", "h3"),
]


def load_and_split(file_path: str, filename: str) -> list[Document]:
    """Load a file and split into chunks.

    Supported: .pdf, .md, .txt, .docx
    """
    ext = os.path.splitext(filename)[1].lower()

    if ext == ".pdf":
        return _load_pdf(file_path)
    elif ext == ".md":
        return _load_markdown(file_path)
    elif ext == ".docx":
        return _load_docx(file_path)
    elif ext == ".txt":
        return _load_text(file_path)
    else:
        raise ValueError(f"不支持的文件格式: {ext}")


def _load_pdf(file_path: str) -> list[Document]:
    from langchain_community.document_loaders import PyMuPDFLoader
    loader = PyMuPDFLoader(file_path)
    docs = loader.load()
    splitter = RecursiveCharacterTextSplitter(chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP)
    return splitter.split_documents(docs)


def _load_markdown(file_path: str) -> list[Document]:
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()

    # Step 1: Split by headers
    header_splitter = MarkdownHeaderTextSplitter(
        headers_to_split_on=MARKDOWN_HEADERS, strip_headers=False
    )
    header_splits = header_splitter.split_text(content)

    # Step 2: Further split by character count
    splitter = RecursiveCharacterTextSplitter(chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP)
    return splitter.split_documents(header_splits)


def _load_docx(file_path: str) -> list[Document]:
    import docx2txt
    text = docx2txt.process(file_path)
    doc = Document(page_content=text, metadata={"source": file_path})
    splitter = RecursiveCharacterTextSplitter(chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP)
    return splitter.split_documents([doc])


def _load_text(file_path: str) -> list[Document]:
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()
    doc = Document(page_content=content, metadata={"source": file_path})
    splitter = RecursiveCharacterTextSplitter(chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP)
    return splitter.split_documents([doc])
